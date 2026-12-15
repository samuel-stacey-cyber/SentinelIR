"""Development episodes only; not reserved formal evaluation material."""

EPISODES = {
    "shared_kiosk": {
        "variant": "dev-01",
        "actor": "legitimate_user",
        "fresh_sessions": True,
        "attempts": [
            ("test_account", "fixture_password"),
            ("alex_demo", "demo_password_1"),
            ("sam_demo", "demo_password_2"),
            ("casey_demo", "demo_password_3"),
            ("jordan_demo", "demo_password_4"),
        ],
    },
    "successful_login": {
        "variant": "dev-01",
        "actor": "legitimate_user",
        "attempts": [
            ("test_account", "fixture_password"),
        ],
    },
    "benign_burst": {
        "variant": "dev-01",
        "actor": "legitimate_user",
        "attempts": [
            ("test_account", "fixture_passwrod"),
        ] * 4 + [
            ("test_account", "fixture_password"),
        ],
    },
    "forgotten_credential": {
        "variant": "dev-01",
        "actor": "legitimate_user",
        "attempts": [
            ("test_account", "fixture_passwrod"),
        ] * 5,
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
