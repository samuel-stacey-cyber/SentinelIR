"""Development episodes only; not reserved formal evaluation material."""

EPISODES = {
    "successful_login": {
        "variant": "dev-01",
        "actor": "legitimate_user",
        "attempts": [
            ("test_account", "fixture_password"),
        ],
    },
    "benign_mistake": {
        "variant": "dev-01",
        "actor": "legitimate_user",
        "attempts": [
            ("test_account", "fixture_passwrod"),
            ("test_account", "fixture_password"),
        ],
    },
    "repeated_failures": {
        "variant": "dev-01",
        "actor": "simulated_attacker",
        "gap_seconds": 0.25,
        "attempts": [
            ("test_account", "wrong-development-password"),
        ] * 5,
    },
    "failures_then_success": {
        "variant": "dev-01",
        "actor": "simulated_attacker",
        "gap_seconds": 0.25,
        "attempts": [
            ("test_account", "wrong-development-password"),
        ] * 5 + [
            ("test_account", "fixture_password"),
        ],
    },
    "multi_account_guessing": {
        "variant": "dev-01",
        "actor": "simulated_attacker",
        "gap_seconds": 0.25,
        "attempts": [
            ("test_account", "wrong-development-password"),
            ("alex_demo", "wrong-development-password"),
            ("sam_demo", "wrong-development-password"),
            ("casey_demo", "wrong-development-password"),
            ("jordan_demo", "wrong-development-password"),
        ],
    },
    "below_threshold": {
        "variant": "dev-01",
        "actor": "simulated_attacker",
        "gap_seconds": 0.25,
        "attempts": [
            ("test_account", "wrong-development-password"),
        ] * 4,
    },
}
