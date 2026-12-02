from pydantic import BaseModel, Field


class AccountDeleteRequest(BaseModel):
    """Confirmation of `DELETE /users/me`. The password is never echoed back in an error."""

    password: str = Field(min_length=1, max_length=128)
