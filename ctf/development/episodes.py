"""Development episodes only; not reserved formal evaluation material."""

EPISODES = {
    "successful_login": {
        "variant": "dev-01",
        "actor": "legitimate_user",
        "attempts": [("test_account", "fixture_password")],
    },
    "benign_mistake": {
        "variant": "dev-01",
        "actor": "legitimate_user",
        "attempts": [
            ("test_account", "fixture_passwrod"),
            ("test_account", "fixture_password"),
        ],
    },
}
