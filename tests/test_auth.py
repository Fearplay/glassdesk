from server.security.auth import TokenAuth


class TestTokenAuth:
    def test_token_generated_on_init(self):
        auth = TokenAuth()
        assert auth.token
        assert len(auth.token) > 30

    def test_tokens_are_unique(self):
        tokens = {TokenAuth().token for _ in range(20)}
        assert len(tokens) == 20

    def test_validate_correct_token(self):
        auth = TokenAuth()
        assert auth.validate(auth.token) is True

    def test_validate_wrong_token(self):
        auth = TokenAuth()
        assert auth.validate("wrong-token") is False

    def test_validate_empty_token(self):
        auth = TokenAuth()
        assert auth.validate("") is False

    def test_regenerate_invalidates_old(self):
        auth = TokenAuth()
        old = auth.token
        new = auth.regenerate()
        assert new != old
        assert auth.validate(old) is False
        assert auth.validate(new) is True

    def test_regenerate_produces_unique(self):
        auth = TokenAuth()
        tokens = set()
        for _ in range(10):
            tokens.add(auth.regenerate())
        assert len(tokens) == 10
