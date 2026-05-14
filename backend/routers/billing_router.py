import logging
import os
import sys
import uuid
from datetime import datetime

import stripe
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from auth import get_current_user
from database import get_session
from models import BotConfig, Subscription, User
from schemas import CheckoutResponse, SubscriptionStatusResponse
from stripe_client import construct_webhook_event, create_checkout_session, create_portal_session

logger = logging.getLogger(__name__)

router = APIRouter()

_BOT_ENGINE_PATH = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "..", "bot_engine"))
if _BOT_ENGINE_PATH not in sys.path:
    sys.path.insert(0, _BOT_ENGINE_PATH)

import runner as _runner_module  # noqa: E402


async def _stop_bot_if_running(user_id_str: str, session: AsyncSession) -> None:
    try:
        _runner_module.stop_bot(user_id_str)
    except KeyError:
        pass

    uid = uuid.UUID(user_id_str)
    result = await session.execute(select(BotConfig).where(BotConfig.user_id == uid))
    config = result.scalar_one_or_none()
    if config and config.is_active:
        config.is_active = False


@router.post("/checkout", response_model=CheckoutResponse)
async def checkout(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(select(Subscription).where(Subscription.user_id == current_user.id))
    sub = result.scalar_one_or_none()
    if sub and sub.status == "active":
        raise HTTPException(status_code=400, detail="Already subscribed.")

    url = create_checkout_session(str(current_user.id), current_user.email)
    return CheckoutResponse(url=url)


@router.post("/portal", response_model=CheckoutResponse)
async def portal(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(select(Subscription).where(Subscription.user_id == current_user.id))
    sub = result.scalar_one_or_none()
    if not sub or not sub.stripe_customer_id:
        raise HTTPException(status_code=404, detail="No subscription found.")

    url = create_portal_session(sub.stripe_customer_id)
    return CheckoutResponse(url=url)


@router.get("/status", response_model=SubscriptionStatusResponse)
async def billing_status(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(select(Subscription).where(Subscription.user_id == current_user.id))
    sub = result.scalar_one_or_none()
    if not sub:
        return SubscriptionStatusResponse(status="none")
    return SubscriptionStatusResponse(
        status=sub.status,
        current_period_end=sub.current_period_end,
        stripe_customer_id=sub.stripe_customer_id,
    )


@router.post("/webhook", status_code=status.HTTP_200_OK)
async def stripe_webhook(request: Request, session: AsyncSession = Depends(get_session)):
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature", "")

    try:
        event = construct_webhook_event(payload, sig_header)
    except stripe.SignatureVerificationError:
        logger.warning("Stripe webhook signature verification failed.")
        raise HTTPException(status_code=400, detail="Invalid signature.")

    event_type = event["type"]
    logger.info("Stripe webhook received: %s", event_type)

    if event_type == "checkout.session.completed":
        data = event["data"]["object"]
        user_id = data.get("client_reference_id")
        customer_id = data.get("customer")
        subscription_id = data.get("subscription")
        if user_id:
            await _upsert_subscription(session, user_id, customer_id, subscription_id, "active")

    elif event_type == "invoice.paid":
        data = event["data"]["object"]
        sub_id = data.get("subscription")
        period_end = data.get("period_end")  # Unix timestamp at top level of invoice object
        if sub_id:
            await _update_subscription_by_stripe_id(session, sub_id, "active", period_end)

    elif event_type == "invoice.payment_failed":
        data = event["data"]["object"]
        sub_id = data.get("subscription")
        if sub_id:
            result = await session.execute(
                select(Subscription).where(Subscription.stripe_subscription_id == sub_id)
            )
            sub = result.scalar_one_or_none()
            if sub:
                sub.status = "past_due"
                await _stop_bot_if_running(str(sub.user_id), session)
                await session.commit()

    elif event_type == "customer.subscription.deleted":
        data = event["data"]["object"]
        sub_id = data.get("id")
        if sub_id:
            result = await session.execute(
                select(Subscription).where(Subscription.stripe_subscription_id == sub_id)
            )
            sub = result.scalar_one_or_none()
            if sub:
                sub.status = "canceled"
                await _stop_bot_if_running(str(sub.user_id), session)
                await session.commit()

    return {"received": True}


async def _upsert_subscription(
    session: AsyncSession,
    user_id: str,
    customer_id: str,
    subscription_id: str,
    status_value: str,
) -> None:
    uid = uuid.UUID(user_id)
    result = await session.execute(select(Subscription).where(Subscription.user_id == uid))
    sub = result.scalar_one_or_none()
    if sub:
        sub.stripe_customer_id = customer_id
        sub.stripe_subscription_id = subscription_id
        sub.status = status_value
    else:
        sub = Subscription(
            user_id=uid,
            stripe_customer_id=customer_id,
            stripe_subscription_id=subscription_id,
            status=status_value,
        )
        session.add(sub)
    await session.commit()
    logger.info("Subscription upserted for user %s: %s", user_id, status_value)


async def _update_subscription_by_stripe_id(
    session: AsyncSession,
    stripe_sub_id: str,
    status_value: str,
    period_end_ts,
) -> None:
    result = await session.execute(
        select(Subscription).where(Subscription.stripe_subscription_id == stripe_sub_id)
    )
    sub = result.scalar_one_or_none()
    if sub:
        sub.status = status_value
        if period_end_ts:
            sub.current_period_end = datetime.utcfromtimestamp(period_end_ts)
        await session.commit()
