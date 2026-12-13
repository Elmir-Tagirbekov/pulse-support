from pydantic import BaseModel, EmailStr, Field


class UserRegister(BaseModel):

    email: EmailStr = Field(
        description="User email address.",
        examples=["user@example.com"]
    )

    password: str = Field(
        min_length=12,
        max_length=128,
        description="User password. Minimum 12 characters."
    )


class UserLogin(BaseModel):

    email: EmailStr = Field(
        description="Registered user email address."
    )

    password: str = Field(
        min_length=1,
        max_length=128,
        description="User password."
    )


class UserResponse(BaseModel):

    id: str = Field(
        description="Unique user identifier."
    )

    email: EmailStr = Field(
        description="User email address."
    )


class TokenResponse(BaseModel):

    access_token: str = Field(
        description="JWT access token."
    )

    token_type: str = Field(
        default="bearer",
        description="Authentication token type."
    )

    user: UserResponse