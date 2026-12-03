"""Session-only subscription management prototype for Tengesa AI."""

from datetime import date, timedelta

import streamlit as st


TRIAL_DAYS = 14
SUBSCRIPTION_STATE_KEY = "tengesa_subscription_state"

PLANS = (
    {
        "key": "starter",
        "name": "Starter",
        "price": 5,
        "audience": "For shops that want the essentials in one place",
        "benefits": (
            "Sales and expense tracking",
            "Product and stock management",
            "Business dashboard and standard reports",
        ),
    },
    {
        "key": "ai_growth",
        "name": "AI Growth",
        "price": 10,
        "audience": "For shops that want AI guidance alongside daily tools",
        "benefits": (
            "Everything in Starter",
            "CAIMEX business questions and AI insights",
            "Natural-language quick sale entry",
            "Stock advice and business report generation",
        ),
    },
)


def _empty_subscription_state():
    return {
        "trial_started_at": None,
        "trial_ends_at": None,
        "selected_plan": None,
    }


def _get_subscription_state():
    state = st.session_state.get(SUBSCRIPTION_STATE_KEY)
    if not isinstance(state, dict):
        state = _empty_subscription_state()

    state.setdefault("trial_started_at", None)
    state.setdefault("trial_ends_at", None)
    state.setdefault("selected_plan", None)

    # Keep plan selections made by the earlier single-file demo version.
    legacy_selection = st.session_state.get("tengesa_selected_subscription_plan")
    if state["selected_plan"] is None and isinstance(legacy_selection, dict):
        state["selected_plan"] = {
            "name": str(legacy_selection.get("name", "Starter")),
            "price": int(legacy_selection.get("price", 5)),
            "selected_at": date.today().isoformat(),
        }

    st.session_state[SUBSCRIPTION_STATE_KEY] = state
    return state


def _trial_status(state, today=None):
    today = today or date.today()
    start_raw = state.get("trial_started_at")
    end_raw = state.get("trial_ends_at")

    if not start_raw or not end_raw:
        return "not_started", 0, None

    try:
        trial_end = date.fromisoformat(str(end_raw))
    except ValueError:
        return "not_started", 0, None

    days_left = max((trial_end - today).days, 0)
    if today < trial_end:
        return "active", days_left, trial_end
    return "ended", 0, trial_end


def _start_trial():
    today = date.today()
    state = _get_subscription_state()
    state["trial_started_at"] = today.isoformat()
    state["trial_ends_at"] = (today + timedelta(days=TRIAL_DAYS)).isoformat()
    st.session_state[SUBSCRIPTION_STATE_KEY] = state


def _select_plan(plan):
    state = _get_subscription_state()
    state["selected_plan"] = {
        "name": plan["name"],
        "price": plan["price"],
        "selected_at": date.today().isoformat(),
    }
    st.session_state[SUBSCRIPTION_STATE_KEY] = state


def _reset_demo_state():
    st.session_state[SUBSCRIPTION_STATE_KEY] = _empty_subscription_state()


def render_subscription_page():
    """Render the same subscription demo from app.py and pages/subscription.py."""
    st.title("Subscription")
    st.caption(
        "Manage a Tengesa AI trial or compare the proposed monthly plans."
    )
    st.warning(
        "Prototype only. Trial and plan status stay in this browser session. "
        "The page does not change product access, save subscription records, "
        "contact EcoCash, or collect a payment.",
        title="Billing is not connected",
    )

    state = _get_subscription_state()
    trial_state, days_left, trial_end = _trial_status(state)
    selected = state.get("selected_plan")

    if trial_state == "active":
        access_label = "14-day AI Growth trial"
        trial_label = f"{days_left} days remaining"
        end_label = trial_end.strftime("%d %b %Y")
    elif trial_state == "ended":
        access_label = "Trial ended"
        trial_label = "Choose a paid plan"
        end_label = trial_end.strftime("%d %b %Y")
    else:
        access_label = "No trial started"
        trial_label = "14 days, no card"
        end_label = "Not started"

    plan_label = (
        f"{selected['name']} selected" if selected else "No plan selected"
    )
    status_cols = st.columns(3)
    status_cols[0].metric("Access status", access_label)
    status_cols[1].metric("Free trial", trial_label)
    status_cols[2].metric("Plan choice", plan_label)

    if selected:
        st.info(
            f"{selected['name']} at ${selected['price']} per month is selected "
            "for this demo. Billing setup is still required before a paid plan can start.",
            title="Plan selected in demo",
        )

    if trial_state == "active":
        st.progress(
            min(days_left / TRIAL_DAYS, 1.0),
            text=f"Trial ends {end_label}",
        )
    elif trial_state == "ended":
        st.caption(f"Your demo trial ended on {end_label}.")
    elif not state.get("trial_started_at"):
        st.button(
            "Start free 14-day trial",
            key="subscription_start_trial",
            type="primary",
            width="stretch",
            on_click=_start_trial,
        )

    st.subheader("Choose a plan")
    st.caption(
        "Prices are proposed USD pilot prices. The 14-day trial includes AI Growth "
        "so a shop can try the full workflow before deciding."
    )

    plan_cols = st.columns(2, gap="large")
    for column, plan in zip(plan_cols, PLANS):
        with column.container(border=True, height="stretch"):
            st.caption(plan["audience"])
            st.subheader(plan["name"])
            st.markdown(f"## ${plan['price']} / month")
            st.caption("Proposed pilot price")
            st.markdown("\n".join(f"- {benefit}" for benefit in plan["benefits"]))
            st.button(
                f"Select {plan['name']} (demo)",
                key=f"subscription_select_{plan['key']}",
                type="primary" if plan["key"] == "ai_growth" else "secondary",
                width="stretch",
                on_click=_select_plan,
                args=(plan,),
            )

    with st.container(border=True):
        st.markdown("#### How Tengesa AI earns revenue")
        st.write(
            "Monthly subscriptions provide the main recurring revenue. "
            "Optional onboarding or data-import help can be priced as a one-time service."
        )
        st.caption(
            "EcoCash subscription billing is planned, but no payment integration is active in this prototype."
        )

    with st.expander("Reset the demo subscription status"):
        st.caption(
            "Reset clears only this browser session's demo trial and plan selection."
        )
        st.button(
            "Reset demo status",
            key="subscription_reset_demo",
            on_click=_reset_demo_state,
        )
