from risk_rules import label_risk, score_transaction


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def base_tx(**overrides):
    """Clean transaction with every signal in its neutral (zero-point) range."""
    tx = {
        "device_risk_score": 10,
        "is_international": 0,
        "amount_usd": 100,
        "velocity_24h": 1,
        "failed_logins_24h": 0,
        "prior_chargebacks": 0,
    }
    tx.update(overrides)
    return tx


# ---------------------------------------------------------------------------
# label_risk — boundary conditions
# ---------------------------------------------------------------------------

class TestLabelRisk:
    def test_low_range(self):
        assert label_risk(0) == "low"
        assert label_risk(29) == "low"

    def test_medium_lower_boundary(self):
        assert label_risk(30) == "medium"

    def test_medium_upper_boundary(self):
        assert label_risk(59) == "medium"

    def test_high_lower_boundary(self):
        assert label_risk(60) == "high"

    def test_high_range(self):
        assert label_risk(100) == "high"


# ---------------------------------------------------------------------------
# Device risk score
# ---------------------------------------------------------------------------

class TestDeviceRiskScore:
    def test_below_threshold_no_points(self):
        assert score_transaction(base_tx(device_risk_score=39)) == 0

    def test_medium_device_adds_10(self):
        assert score_transaction(base_tx(device_risk_score=40)) == 10
        assert score_transaction(base_tx(device_risk_score=69)) == 10

    def test_high_device_adds_25(self):
        assert score_transaction(base_tx(device_risk_score=70)) == 25
        assert score_transaction(base_tx(device_risk_score=100)) == 25

    def test_higher_device_risk_means_higher_score(self):
        low = score_transaction(base_tx(device_risk_score=10))
        medium = score_transaction(base_tx(device_risk_score=50))
        high = score_transaction(base_tx(device_risk_score=80))
        assert high > medium > low


# ---------------------------------------------------------------------------
# International flag
# ---------------------------------------------------------------------------

class TestInternationalFlag:
    def test_domestic_no_points(self):
        assert score_transaction(base_tx(is_international=0)) == 0

    def test_international_adds_15(self):
        assert score_transaction(base_tx(is_international=1)) == 15


# ---------------------------------------------------------------------------
# Transaction amount
# ---------------------------------------------------------------------------

class TestAmountUsd:
    def test_small_amount_no_points(self):
        assert score_transaction(base_tx(amount_usd=499)) == 0

    def test_medium_amount_adds_10(self):
        assert score_transaction(base_tx(amount_usd=500)) == 10
        assert score_transaction(base_tx(amount_usd=999)) == 10

    def test_large_amount_adds_25(self):
        assert score_transaction(base_tx(amount_usd=1000)) == 25
        assert score_transaction(base_tx(amount_usd=5000)) == 25

    def test_larger_amount_means_higher_score(self):
        small = score_transaction(base_tx(amount_usd=100))
        medium = score_transaction(base_tx(amount_usd=750))
        large = score_transaction(base_tx(amount_usd=2000))
        assert large > medium > small


# ---------------------------------------------------------------------------
# Transaction velocity
# ---------------------------------------------------------------------------

class TestVelocity24h:
    def test_low_velocity_no_points(self):
        assert score_transaction(base_tx(velocity_24h=2)) == 0

    def test_medium_velocity_adds_5(self):
        assert score_transaction(base_tx(velocity_24h=3)) == 5
        assert score_transaction(base_tx(velocity_24h=5)) == 5

    def test_high_velocity_adds_20(self):
        assert score_transaction(base_tx(velocity_24h=6)) == 20
        assert score_transaction(base_tx(velocity_24h=20)) == 20

    def test_higher_velocity_means_higher_score(self):
        low = score_transaction(base_tx(velocity_24h=1))
        medium = score_transaction(base_tx(velocity_24h=4))
        high = score_transaction(base_tx(velocity_24h=10))
        assert high > medium > low


# ---------------------------------------------------------------------------
# Failed logins
# ---------------------------------------------------------------------------

class TestFailedLogins24h:
    def test_zero_failed_logins_no_points(self):
        assert score_transaction(base_tx(failed_logins_24h=0)) == 0

    def test_one_failed_login_no_points(self):
        assert score_transaction(base_tx(failed_logins_24h=1)) == 0

    def test_moderate_failed_logins_adds_10(self):
        assert score_transaction(base_tx(failed_logins_24h=2)) == 10
        assert score_transaction(base_tx(failed_logins_24h=4)) == 10

    def test_high_failed_logins_adds_20(self):
        assert score_transaction(base_tx(failed_logins_24h=5)) == 20
        assert score_transaction(base_tx(failed_logins_24h=10)) == 20

    def test_more_failed_logins_means_higher_score(self):
        none = score_transaction(base_tx(failed_logins_24h=0))
        moderate = score_transaction(base_tx(failed_logins_24h=3))
        high = score_transaction(base_tx(failed_logins_24h=6))
        assert high > moderate > none


# ---------------------------------------------------------------------------
# Prior chargebacks
# ---------------------------------------------------------------------------

class TestPriorChargebacks:
    def test_no_prior_chargebacks_no_points(self):
        assert score_transaction(base_tx(prior_chargebacks=0)) == 0

    def test_one_prior_chargeback_adds_5(self):
        assert score_transaction(base_tx(prior_chargebacks=1)) == 5

    def test_multiple_prior_chargebacks_adds_20(self):
        assert score_transaction(base_tx(prior_chargebacks=2)) == 20
        assert score_transaction(base_tx(prior_chargebacks=5)) == 20

    def test_more_chargebacks_means_higher_score(self):
        zero = score_transaction(base_tx(prior_chargebacks=0))
        one = score_transaction(base_tx(prior_chargebacks=1))
        two = score_transaction(base_tx(prior_chargebacks=2))
        assert two > one > zero


# ---------------------------------------------------------------------------
# Score clamping
# ---------------------------------------------------------------------------

class TestScoreClamping:
    def test_clean_transaction_scores_zero(self):
        assert score_transaction(base_tx()) == 0

    def test_score_never_negative(self):
        assert score_transaction(base_tx()) >= 0

    def test_score_never_exceeds_100(self):
        tx = base_tx(
            device_risk_score=100,
            is_international=1,
            amount_usd=10_000,
            velocity_24h=100,
            failed_logins_24h=100,
            prior_chargebacks=10,
        )
        assert score_transaction(tx) == 100


# ---------------------------------------------------------------------------
# Combined business scenarios
# ---------------------------------------------------------------------------

class TestBusinessScenarios:
    def test_all_high_risk_signals_label_high(self):
        tx = base_tx(
            device_risk_score=90,
            is_international=1,
            amount_usd=2000,
            velocity_24h=10,
            failed_logins_24h=5,
            prior_chargebacks=3,
        )
        assert label_risk(score_transaction(tx)) == "high"

    def test_card_testing_pattern_is_at_least_medium_risk(self):
        # High velocity + international + prior fraud history scores 55 → medium
        tx = base_tx(is_international=1, velocity_24h=8, prior_chargebacks=2)
        score = score_transaction(tx)
        assert label_risk(score) != "low"

    def test_account_takeover_pattern_is_high_risk(self):
        # Suspicious device + many failed logins + international
        tx = base_tx(device_risk_score=80, failed_logins_24h=6, is_international=1)
        score = score_transaction(tx)
        assert label_risk(score) == "high"

    def test_repeat_fraudster_large_purchase_is_at_least_medium_risk(self):
        # Prior chargebacks + large amount scores 45 → medium
        tx = base_tx(prior_chargebacks=2, amount_usd=1500)
        score = score_transaction(tx)
        assert label_risk(score) != "low"

    def test_low_risk_profile_stays_low(self):
        tx = base_tx(amount_usd=200, device_risk_score=20, velocity_24h=1)
        score = score_transaction(tx)
        assert label_risk(score) == "low"

    def test_risky_device_international_is_at_least_medium(self):
        tx = base_tx(device_risk_score=75, is_international=1)
        score = score_transaction(tx)
        assert label_risk(score) in ("medium", "high")
