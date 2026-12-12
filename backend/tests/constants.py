"""Constants shared by tests. Never reuse these values outside tests."""

# 40 characters, varied, not a placeholder: passes the JWT secret policy.
TEST_JWT_SECRET = "t3sT-s3cr3t-only-for-automated-tests-9Zq"

# Master key of the second factor (change `admin-security`, PR-2); differs from the JWT secret.
TEST_MFA_KEY = "m4F-k3y-only-for-automated-tests-Wq7Lp2"
