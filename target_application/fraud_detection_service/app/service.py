
def evaluate_fraud(data):
    score = 0
    reasons = []

    # Compare countries only when both are available
    if (
        data.billing_country
        and data.shipping_country
        and data.billing_country.lower() != data.shipping_country.lower()
    ):
        score += 25
        reasons.append("Billing and shipping countries differ")

    if data.total_amount > 1000:
        score += 20
        reasons.append("High order value")

    if data.account_age_days is not None and data.account_age_days < 7:
        score += 20
        reasons.append("New customer account")

    if (
        data.previous_chargebacks is not None
        and data.previous_chargebacks > 0
    ):
        score += 35
        reasons.append("Previous chargebacks")

    if data.payment_method.lower() not in ["credit_card", "debit_card"]:
        score += 10
        reasons.append("Unusual payment method")

    score = min(score, 100)

    if score >= 60:
        decision = "REJECT"
    elif score >= 30:
        decision = "REVIEW"
    else:
        decision = "APPROVE"

    return {
        "risk_score": score,
        "decision": decision,
        "reasons": reasons
    }
