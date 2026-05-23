from sqlmodel import SQLModel as Silian_SQLModel, create_engine as Silian_create_engine, Session as Silian_Session, select as Silian_select, or_ as Silian_or_, column as Silian_column, Field as Silian_Field, Column as Silian_Column
from sqlalchemy.dialects.mysql import LONGTEXT as Silian_LONGTEXT
from typing import Union as Silian_Union, Optional as Silian_Optional, Sequence as Silian_Sequence
from core.env import *
from pydantic import BaseModel as Silian_BaseModel
from core.classes import *
from datetime import datetime as Silian_datetime

class User(Silian_SQLModel, table=True):
    id: int | None = Silian_Field(default=None, primary_key=True)
    username: str
    email: str
    password: str
    isAdmin: bool = False

class TempUser(Silian_SQLModel, table=True):
    id: int | None = Silian_Field(default=None, primary_key=True)
    email: str
    username: str
    password: str
    token: str
    expiry: int

class UserLogin(Silian_SQLModel, table=True):
    id: int | None = Silian_Field(default=None, primary_key=True)
    email: str
    cookie: str
    time: int

class Product(Silian_SQLModel, table=True):
    id: int | None = Silian_Field(default=None, primary_key=True)
    name: str
    type: int
    price: float
    description: str
    image: str | None
    stock: int | None
    sales: int = 0
    isVerified: bool = False
    isUnlimited: bool = False
    ownerId: int
    time: int

class ProductFetchResonse(Silian_BaseModel):
    products: Silian_Sequence[Product]
    maxPage: int
    page: int

class ProductType(Silian_SQLModel, table=True):
    id: int | None = Silian_Field(default=None, primary_key=True)
    type: str

class Trade(Silian_SQLModel, table=True):
    id: int | None = Silian_Field(default=None, primary_key=True)
    buyerId: int
    sellerId: int
    buyerEmail: str
    sellerEmail: str
    productId: int
    count: int
    total: float
    status: str = 'pending'

class Log(Silian_SQLModel, table=True):
    id: int | None = Silian_Field(default=None, primary_key=True)
    time: str
    userAgent: str
    ip: str | None = None
    url: str
    method: str
    status: int
    response: str = Silian_Field(sa_column=Silian_Column(Silian_LONGTEXT))
    port: int | None = None
Silian_engine = Silian_create_engine(Silian_database_url)

def create_db_and_tables() -> None:
    Silian_SQLModel.metadata.create_all(Silian_engine)

def create_temporary_user(Silian_user: TempUser) -> bool:
    with Silian_Session(Silian_engine) as Silian_session:
        Silian_existing_user = Silian_session.exec(Silian_select(User).where(Silian_or_(User.email == Silian_user.email, User.username == Silian_user.username))).first()
        Silian_existing_temp_user = Silian_session.exec(Silian_select(TempUser).where(Silian_or_(TempUser.email == Silian_user.email, TempUser.username == Silian_user.username))).first()
        if Silian_existing_temp_user or Silian_existing_user:
            return False
        Silian_session.add(Silian_user)
        Silian_session.commit()
        return True

def create_user(Silian_user: User) -> bool:
    try:
        with Silian_Session(Silian_engine) as Silian_session:
            Silian_session.add(Silian_user)
            Silian_session.commit()
            return True
    except Exception:
        return False

def create_user_login(Silian_user: UserLogin) -> bool:
    try:
        with Silian_Session(Silian_engine) as Silian_session:
            Silian_session.add(Silian_user)
            Silian_session.commit()
            return True
    except Exception:
        return False

def remove_user_login(Silian_user: UserLogin) -> bool:
    try:
        with Silian_Session(Silian_engine) as Silian_session:
            Silian_session.delete(Silian_user)
            Silian_session.commit()
            return True
    except Exception:
        return False

def get_user_login_by_cookie(Silian_cookie: str) -> Silian_Union[UserLogin, None]:
    with Silian_Session(Silian_engine) as Silian_session:
        return Silian_session.exec(Silian_select(UserLogin).where(UserLogin.cookie == Silian_cookie)).first()

def remove_temporary_user(Silian_user: TempUser) -> None:
    try:
        with Silian_Session(Silian_engine) as Silian_session:
            Silian_session.delete(Silian_user)
            Silian_session.commit()
    except Exception:
        pass

def get_user_by_email(Silian_email: str) -> Silian_Union[User, None]:
    with Silian_Session(Silian_engine) as Silian_session:
        return Silian_session.exec(Silian_select(User).where(User.email == Silian_email)).first()

def get_temp_user_by_token(Silian_token: str) -> Silian_Union[TempUser, None]:
    with Silian_Session(Silian_engine) as Silian_session:
        return Silian_session.exec(Silian_select(TempUser).where(TempUser.token == Silian_token).where(TempUser.expiry >= Silian_datetime.now().timestamp())).first()

def get_temp_user_by_email(Silian_email: str) -> Silian_Union[TempUser, None]:
    with Silian_Session(Silian_engine) as Silian_session:
        return Silian_session.exec(Silian_select(TempUser).where(TempUser.email == Silian_email).where(TempUser.expiry >= Silian_datetime.now().timestamp())).first()

def get_products(Silian_page: int, Silian_row: int, Silian_type: Silian_Optional[int]=None, Silian_keyword: Silian_Optional[str]=None) -> ProductFetchResonse:
    try:
        with Silian_Session(Silian_engine) as Silian_session:
            Silian_query = Silian_select(Product).where(Product.isVerified == True)
            if Silian_type:
                Silian_query = Silian_query.where(Product.type == Silian_type)
            if Silian_keyword:
                Silian_query = Silian_query.filter(Silian_or_(Silian_column('name').like('%{}%'.format(Silian_keyword)), Silian_column('description').like('%{}%'.format(Silian_keyword)), Silian_column('id').like('%{}%'.format(Silian_keyword))))
            return ProductFetchResonse(products=Silian_session.exec(Silian_query.offset(Silian_page * Silian_row).limit(Silian_row)).all(), maxPage=len(Silian_session.exec(Silian_select(Product)).all()) // Silian_row, page=Silian_page)
    except Exception:
        return ProductFetchResonse(products=[], maxPage=1, page=1)

def create_product(Silian_product: Product) -> bool:
    try:
        with Silian_Session(Silian_engine) as Silian_session:
            Silian_session.add(Silian_product)
            Silian_session.commit()
            return True
    except Exception:
        return False

def get_product_types() -> Silian_Sequence[ProductType]:
    with Silian_Session(Silian_engine) as Silian_session:
        return Silian_session.exec(Silian_select(ProductType)).all()

def verify_admin_by_email(Silian_email: str) -> bool:
    with Silian_Session(Silian_engine) as Silian_session:
        Silian_user = Silian_session.exec(Silian_select(User).where(User.email == Silian_email)).first()
        return Silian_user.isAdmin if Silian_user else False

def get_all_products() -> Silian_Sequence[Product]:
    with Silian_Session(Silian_engine) as Silian_session:
        return Silian_session.exec(Silian_select(Product)).all()

def get_product_by_id(Silian_id: int, Silian_verified: bool) -> Silian_Union[Product, None]:
    with Silian_Session(Silian_engine) as Silian_session:
        Silian_query = Silian_select(Product).where(Product.id == Silian_id)
        if Silian_verified:
            Silian_query = Silian_query.where(Product.isVerified == True)
        return Silian_session.exec(Silian_query).first()

def change_product(Silian_request: ProductChangeRequest) -> bool:
    try:
        with Silian_Session(Silian_engine) as Silian_session:
            Silian_db_product = Silian_session.get(Product, Silian_request.id)
            if Silian_db_product:
                Silian_db_product.isVerified = Silian_request.isVerified
                Silian_db_product.stock = Silian_request.stock
                Silian_db_product.sales = Silian_request.sales
                Silian_session.commit()
                return True
            return False
    except Exception:
        return False

def get_user_by_id(Silian_id: int) -> Silian_Union[User, None]:
    with Silian_Session(Silian_engine) as Silian_session:
        return Silian_session.exec(Silian_select(User).where(User.id == Silian_id)).first()

def remove_product_type_by_id(Silian_id: int) -> bool:
    try:
        with Silian_Session(Silian_engine) as Silian_session:
            Silian_product_type = Silian_session.exec(Silian_select(ProductType).where(ProductType.id == Silian_id)).first()
            Silian_session.delete(Silian_product_type)
            Silian_session.commit()
            return True
    except Exception:
        return False

def create_product_type(Silian_product_type: ProductType) -> bool:
    try:
        with Silian_Session(Silian_engine) as Silian_session:
            Silian_session.add(Silian_product_type)
            Silian_session.commit()
            return True
    except Exception:
        return False

def create_trade(Silian_trade: Trade) -> bool:
    try:
        with Silian_Session(Silian_engine) as Silian_session:
            Silian_session.add(Silian_trade)
            Silian_session.commit()
            Silian_session.refresh(Silian_trade)
            return True
    except Exception:
        return False

def get_trade_by_id(Silian_id: int) -> Silian_Union[Trade, None]:
    with Silian_Session(Silian_engine) as Silian_session:
        return Silian_session.exec(Silian_select(Trade).where(Trade.id == Silian_id)).first()

def change_trade(Silian_request: TradeChangeRequest) -> bool:
    try:
        with Silian_Session(Silian_engine) as Silian_session:
            Silian_db_trade = Silian_session.get(Trade, Silian_request.id)
            if Silian_db_trade:
                Silian_db_trade.status = Silian_request.status
                Silian_session.commit()
                return True
            return False
    except Exception:
        return False

def change_product_type(Silian_request: ProductTypeChangeRequest) -> bool:
    try:
        with Silian_Session(Silian_engine) as Silian_session:
            Silian_db_trade = Silian_session.get(ProductType, Silian_request.id)
            if Silian_db_trade:
                Silian_db_trade.type = Silian_request.type
                Silian_session.commit()
                return True
            return False
    except Exception:
        return False

def get_product_type_by_id(Silian_id: int) -> Silian_Union[ProductType, None]:
    with Silian_Session(Silian_engine) as Silian_session:
        return Silian_session.exec(Silian_select(ProductType).where(ProductType.id == Silian_id)).first()

def remove_product_by_id(Silian_id: int) -> bool:
    try:
        with Silian_Session(Silian_engine) as Silian_session:
            Silian_product = Silian_session.exec(Silian_select(Product).where(Product.id == Silian_id)).first()
            Silian_session.delete(Silian_product)
            Silian_session.commit()
            return True
    except Exception:
        return False

def create_log(Silian_log: Log) -> bool:
    try:
        with Silian_Session(Silian_engine) as Silian_session:
            Silian_session.add(Silian_log)
            Silian_session.commit()
            Silian_session.refresh(Silian_log)
            return True
    except Exception as Silian_e:
        print(Silian_e)
        return False

def get_all_users() -> Silian_Sequence[User]:
    with Silian_Session(Silian_engine) as Silian_session:
        return Silian_session.exec(Silian_select(User)).all()

def get_all_logs() -> Silian_Sequence[Log]:
    with Silian_Session(Silian_engine) as Silian_session:
        return Silian_session.exec(Silian_select(Log)).all()
