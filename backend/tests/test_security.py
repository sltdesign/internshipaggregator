from app.security import create_access_token, decode_access_token, hash_password, verify_password


def test_password_hash_and_verify():
    encoded = hash_password("correct horse battery staple")
    assert encoded != "correct horse battery staple"
    assert verify_password("correct horse battery staple", encoded)
    assert not verify_password("wrong password", encoded)


def test_access_token_round_trip():
    token = create_access_token("student-123")
    assert decode_access_token(token) == "student-123"


def test_invalid_token_is_rejected():
    assert decode_access_token("not-a-valid-token") is None
