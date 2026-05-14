import logging

import stripe

from config import cfg

logger = logging.getLogger(__name__)

stripe.api_key = cfg.stripe_secret_key


def create_checkout_session(user_id: str, user_email: str) -> str:
    """Create a Stripe Checkout Session and return the redirect URL."""
    session = stripe.checkout.Session.create(
        mode="subscription",
        line_items=[{"price": cfg.stripe_price_id, "quantity": 1}],
        customer_email=user_email,
        client_reference_id=user_id,
        success_url=f"{cfg.frontend_url}/dashboard?subscribed=true",
        cancel_url=f"{cfg.frontend_url}/billing",
    )
    return session.url


def create_portal_session(stripe_customer_id: str) -> str:
    """Create a Stripe Billing Portal session and return the redirect URL."""
    session = stripe.billing_portal.Session.create(
        customer=stripe_customer_id,
        return_url=f"{cfg.frontend_url}/billing",
    )
    return session.url


def construct_webhook_event(payload: bytes, sig_header: str) -> stripe.Event:
    """
    Verify and parse a Stripe webhook event.
    Raises stripe.error.SignatureVerificationError on mismatch.
    """
    return stripe.Webhook.construct_event(payload, sig_header, cfg.stripe_webhook_secret)
