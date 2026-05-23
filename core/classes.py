from pydantic import BaseModel as Silian_BaseModel
from typing import Optional as Silian_Optional, Any as Silian_Any, Union as Silian_Union

class UserRegisterRequest(Silian_BaseModel):
    email: str
    username: str
    password: str
    turnstileToken: str

class UserVerifyRequest(Silian_BaseModel):
    token: str

class UserLoginRequest(Silian_BaseModel):
    email: str
    password: str
    turnstileToken: str

class ProductDetailRequest(Silian_BaseModel):
    id: int

class ProductFetchRequest(Silian_BaseModel):
    page: int
    row: int
    type: Silian_Optional[int] = None
    keyword: Silian_Optional[str] = None

class ProductCreateRequest(Silian_BaseModel):
    name: str
    type: int
    price: float
    description: str
    image: str | None
    stock: int | None
    isUnlimited: bool
    turnstileToken: str

class ProductTypeRemoveRequest(Silian_BaseModel):
    id: int

class TradeDetailFetchRequest(Silian_BaseModel):
    id: int

class ProductTypeCreateRequest(Silian_BaseModel):
    type: str

class ProductTypeChangeRequest(Silian_BaseModel):
    id: int
    type: str

class COSCredentialGenerateRequest(Silian_BaseModel):
    fileName: str

class ProductChangeRequest(Silian_BaseModel):
    id: int
    isVerified: bool
    stock: int | None
    sales: int
    details: Silian_Union[str, None] = None

class ProductRemoveRequest(Silian_BaseModel):
    id: int

class ProductBuyRequest(Silian_BaseModel):
    id: int
    turnstileToken: str
    count: int

class TradeChangeRequest(Silian_BaseModel):
    id: int
    status: str

class UserProfileFetchRequest(Silian_BaseModel):
    id: int

class Response(Silian_BaseModel):
    success: bool
    message: Silian_Optional[str] = None
    data: Silian_Optional[Silian_Any] = None
