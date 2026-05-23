from fastapi import FastAPI as Silian_FastAPI
from fastapi.middleware.cors import CORSMiddleware as Silian_CORSMiddleware
from fastapi.responses import JSONResponse as Silian_JSONResponse, RedirectResponse as Silian_RedirectResponse, Response as Silian_StarletteResponse
from fastapi.requests import Request as Silian_Request
from starlette.middleware.base import BaseHTTPMiddleware as Silian_BaseHTTPMiddleware
from contextlib import asynccontextmanager as Silian_asynccontextmanager
from qcloud_cos import CosConfig as Silian_CosConfig, CosS3Client as Silian_CosS3Client
from core.orm import *
from core.classes import *
from core.email import *
from core.utils import *
from datetime import datetime as Silian_datetime, timedelta as Silian_timedelta
import hashlib as Silian_hashlib
import random as Silian_random
import os as Silian_os
import bcrypt as Silian_bcrypt

@Silian_asynccontextmanager
async def lifespan(Silian_unused: Silian_FastAPI):
    print('Starting up...')
    create_db_and_tables()
    yield
Silian_app = Silian_FastAPI(lifespan=lifespan)
app = Silian_app
Silian_app.add_middleware(Silian_CORSMiddleware, allow_origins=['http://localhost:5173', 'https://wismart.hfiuc.org'], allow_credentials=True, allow_methods=['*'], allow_headers=['*'])

class LogMiddleware(Silian_BaseHTTPMiddleware):

    async def dispatch(Silian_self, Silian_request: Silian_Request, Silian_call_next):
        Silian_response: Silian_Any = await Silian_call_next(Silian_request)
        Silian_result = b''
        async for Silian_chunk in Silian_response.body_iterator:
            Silian_result += Silian_chunk
        Silian_log = Log(time=Silian_datetime.now().strftime('%Y-%m-%dT%H:%M:%S.%fZ'), userAgent=Silian_request.headers.get('User-Agent', ''), ip=Silian_request.client.host if Silian_request.client else None, port=Silian_request.client.port if Silian_request.client else None, url=Silian_request.url.path, method=Silian_request.method, status=Silian_response.status_code, response=Silian_result.decode())
        if Silian_request.url.path != '/api/logs/all':
            create_log(Silian_log)
        return Silian_StarletteResponse(content=Silian_result, status_code=Silian_response.status_code, headers=dict(Silian_response.headers))
Silian_app.add_middleware(LogMiddleware)

def password_hash(Silian_password: str) -> str:
    Silian_salt = Silian_bcrypt.gensalt()
    Silian_hashed = Silian_bcrypt.hashpw(Silian_password.encode(), Silian_salt)
    return Silian_hashed.decode()

def verify_password(Silian_password: str, Silian_hashed: str) -> bool:
    return Silian_bcrypt.checkpw(Silian_password.encode(), Silian_hashed.encode())

@Silian_app.get('/')
def _() -> Silian_RedirectResponse:
    return Silian_RedirectResponse('https://wismart.hfiuc.org')

@Silian_app.post('/api/user/register')
def _(Silian_request: UserRegisterRequest) -> Response:
    if not verify_turnstile_token(Silian_request.turnstileToken):
        return Response(success=False, message='请通过人机验证。')
    Silian_token = Silian_hashlib.md5((Silian_request.email + Silian_request.username + str(Silian_random.randint(100000, 999999))).encode()).hexdigest()
    Silian_user = TempUser(email=Silian_request.email, username=Silian_request.username, password=password_hash(Silian_request.password), token=Silian_token, expiry=int((Silian_datetime.now() + Silian_timedelta(minutes=5)).timestamp()))
    try:
        Silian_exist = create_temporary_user(Silian_user)
        if not Silian_exist:
            return Response(success=False, message='用户已存在。')
        send_verification_email(Silian_request.email, Silian_request.username, Silian_token)
        return Response(success=True, message='用户创建成功。验证邮件已发送到你的邮箱。验证邮件在 5 分钟内有效。')
    except Exception:
        return Response(success=False, message='创建用户失败。')

@Silian_app.post('/api/user/verify_email')
def _(Silian_request: UserVerifyRequest) -> Response:
    Silian_user = get_temp_user_by_token(Silian_request.token)
    if not Silian_user:
        return Response(success=False, message='令牌已过期。')
    remove_temporary_user(Silian_user)
    Silian_new_user = User(username=Silian_user.username, email=Silian_user.email, password=Silian_user.password)
    Silian_result = create_user(Silian_new_user)
    if not Silian_result:
        return Response(success=False, message='创建用户失败。')
    return Response(success=True, message='用户验证成功。')

@Silian_app.post('/api/user/login')
def _(Silian_request: UserLoginRequest) -> Silian_JSONResponse:
    if not verify_turnstile_token(Silian_request.turnstileToken):
        return Silian_JSONResponse(Response(success=False, message='请通过人机验证。').model_dump())
    Silian_user = get_user_by_email(Silian_request.email)
    Silian_temp_user = get_temp_user_by_email(Silian_request.email)
    if not Silian_user:
        if not Silian_temp_user:
            return Silian_JSONResponse(Response(success=False, message='用户未找到。').model_dump())
        return Silian_JSONResponse(Response(success=False, message='用户未验证。').model_dump())
    if verify_password(Silian_request.password, Silian_user.password):
        Silian_response = Silian_JSONResponse(Response(success=True, message='登录成功。').model_dump())
        Silian_cookie = Silian_hashlib.md5((Silian_user.password + Silian_user.email + Silian_user.username + str(Silian_random.randint(100000, 999999))).encode()).hexdigest()
        Silian_result = create_user_login(UserLogin(email=Silian_user.email, cookie=Silian_cookie, time=int((Silian_datetime.now() + Silian_timedelta(hours=1)).timestamp())))
        if not Silian_result:
            return Silian_JSONResponse(Response(success=False, message='登陆失败。').model_dump())
        Silian_response.set_cookie('WISMARTCOOKIE', Silian_cookie, expires=3600)
        return Silian_response
    return Silian_JSONResponse(Response(success=False, message='用户名或密码错误。').model_dump())

@Silian_app.get('/api/user/logout')
def _(Silian_request: Silian_Request) -> Silian_JSONResponse:
    Silian_cookie = Silian_request.cookies.get('WISMARTCOOKIE')
    if not Silian_cookie:
        return Silian_JSONResponse(Response(success=False, message='未登录。').model_dump())
    Silian_user = get_user_login_by_cookie(Silian_cookie)
    if not Silian_user:
        return Silian_JSONResponse(Response(success=False, message='未登录。').model_dump())
    Silian_result = remove_user_login(Silian_user)
    if not Silian_result:
        return Silian_JSONResponse(Response(success=False, message='登出失败。').model_dump())
    Silian_response = Silian_JSONResponse(Response(success=True, message='登出成功。').model_dump())
    Silian_response.delete_cookie('WISMARTCOOKIE')
    return Silian_response

@Silian_app.get('/api/user/all')
def _(Silian_request: Silian_Request) -> Response:
    Silian_cookie = Silian_request.cookies.get('WISMARTCOOKIE')
    if not Silian_cookie:
        return Response(success=False, message='未登录。')
    Silian_admin = False
    if Silian_cookie:
        Silian_login = get_user_login_by_cookie(Silian_cookie)
        Silian_user = get_user_by_email(Silian_login.email) if Silian_login else None
        if not Silian_user:
            return Response(success=False, message='未登录。')
        Silian_admin = verify_admin_by_email(Silian_user.email)
    if not Silian_admin:
        return Response(success=False, message='无访问权限。')
    Silian_db_users = get_all_users()
    Silian_users = [{'id': Silian_user.id, 'email': Silian_user.email, 'username': Silian_user.username} for Silian_user in Silian_db_users]
    return Response(success=True, data=Silian_users)

@Silian_app.get('/api/user/verify_login')
def _(Silian_request: Silian_Request) -> Response:
    Silian_cookie = Silian_request.cookies.get('WISMARTCOOKIE')
    if not Silian_cookie:
        return Response(success=True, data=False)
    Silian_login = get_user_login_by_cookie(Silian_cookie)
    if not Silian_login:
        return Response(success=True, data=False)
    if Silian_login.time < int(Silian_datetime.now().timestamp()):
        return Response(success=True, data=False)
    return Response(success=True, data=True)

@Silian_app.get('/api/user/verify_admin')
def _(Silian_request: Silian_Request) -> Response:
    Silian_cookie = Silian_request.cookies.get('WISMARTCOOKIE')
    if not Silian_cookie:
        return Response(success=False, data=False)
    Silian_login = get_user_login_by_cookie(Silian_cookie)
    if not Silian_login:
        return Response(success=False, data=False)
    Silian_admin = verify_admin_by_email(Silian_login.email)
    return Response(success=True, data=Silian_admin)

@Silian_app.post('/api/product/get')
def _(Silian_request: ProductFetchRequest) -> Response:
    Silian_types = [Silian_type.id for Silian_type in get_product_types()]
    if Silian_request.page < 0 or Silian_request.row < 1 or Silian_request.row > 50 or (Silian_request.type and Silian_request.type not in Silian_types) or (Silian_request.keyword and Silian_request.keyword == ''):
        return Response(success=False, message='参数错误。')
    Silian_types = get_product_types()
    Silian_products = get_products(Silian_request.page, Silian_request.row, Silian_request.type, Silian_request.keyword)
    Silian_config = Silian_CosConfig(Region=Silian_cos_region, SecretId=Silian_cos_secret_id, SecretKey=Silian_cos_secret_key)
    Silian_cos = Silian_CosS3Client(Silian_config)
    for Silian_product in Silian_products.products:
        Silian_product.image = get_presigned_url(Silian_product.image, Silian_cos) if Silian_product.image else None
    return Response(success=True, data=Silian_products)

@Silian_app.post('/api/product/detail')
def _(Silian_request: ProductDetailRequest) -> Response:
    Silian_product = get_product_by_id(Silian_request.id, True)
    if not Silian_product:
        return Response(success=False, message='无效的商品。')
    Silian_config = Silian_CosConfig(Region=Silian_cos_region, SecretId=Silian_cos_secret_id, SecretKey=Silian_cos_secret_key)
    Silian_cos = Silian_CosS3Client(Silian_config)
    Silian_product.image = get_presigned_url(Silian_product.image, Silian_cos) if Silian_product.image else None
    return Response(success=True, data=Silian_product)

@Silian_app.get('/api/product/all')
def _(Silian_request: Silian_Request) -> Response:
    Silian_cookie = Silian_request.cookies.get('WISMARTCOOKIE')
    if not Silian_cookie:
        return Response(success=False, message='未登录。')
    Silian_admin = False
    if Silian_cookie:
        Silian_login = get_user_login_by_cookie(Silian_cookie)
        Silian_user = get_user_by_email(Silian_login.email) if Silian_login else None
        if not Silian_user:
            return Response(success=False, message='未登录。')
        Silian_admin = verify_admin_by_email(Silian_user.email)
    if not Silian_admin:
        return Response(success=False, message='无访问权限。')
    Silian_products = get_all_products()
    Silian_config = Silian_CosConfig(Region=Silian_cos_region, SecretId=Silian_cos_secret_id, SecretKey=Silian_cos_secret_key)
    Silian_cos = Silian_CosS3Client(Silian_config)
    for Silian_product in Silian_products:
        Silian_product.image = get_presigned_url(Silian_product.image, Silian_cos) if Silian_product.image else None
    return Response(success=True, data=Silian_products)

@Silian_app.post('/api/product/new')
def _(Silian_request: Silian_Request, Silian_body: ProductCreateRequest) -> Response:
    if not verify_turnstile_token(Silian_body.turnstileToken):
        return Response(success=False, message='请通过人机验证。')
    Silian_cookie = Silian_request.cookies.get('WISMARTCOOKIE')
    if not Silian_cookie:
        return Response(success=False, message='未登录。')
    Silian_login = get_user_login_by_cookie(Silian_cookie)
    Silian_user = get_user_by_email(Silian_login.email) if Silian_login else None
    if not Silian_user:
        return Response(success=False, message='未登录。')
    Silian_types = get_product_types()
    Silian_data = [Silian_type.id for Silian_type in Silian_types]
    if Silian_body.type not in Silian_data:
        return Response(success=False, message='无效的商品类型。')
    if Silian_body.price < 1 or (not Silian_body.isUnlimited and (not Silian_body.stock or Silian_body.stock < 1)):
        return Response(success=False, message='价格或库存错误。')
    Silian_product = Product(name=Silian_body.name, type=Silian_body.type, price=Silian_body.price, description=Silian_body.description, image=Silian_body.image, stock=Silian_body.stock, isUnlimited=Silian_body.isUnlimited, ownerId=Silian_user.id or -1, time=int(Silian_datetime.now().timestamp()))
    Silian_result = create_product(Silian_product)
    if not Silian_result:
        return Response(success=False, message='创建商品失败。')
    return Response(success=True, message='商品创建成功。')

@Silian_app.get('/api/product/types')
def _() -> Response:
    return Response(success=True, data=get_product_types())

@Silian_app.get('/api')
@Silian_app.post('/api/cos/credential')
def _(Silian_request: Silian_Request, Silian_body: COSCredentialGenerateRequest) -> Response:
    Silian_cookie = Silian_request.cookies.get('WISMARTCOOKIE')
    if not Silian_cookie:
        return Response(success=False, message='未登录。')
    Silian_login = get_user_login_by_cookie(Silian_cookie)
    Silian_user = get_user_by_email(Silian_login.email) if Silian_login else None
    if not Silian_user:
        return Response(success=False, message='未登录。')
    Silian_unused, Silian_ext = Silian_os.path.splitext(Silian_body.fileName)
    if Silian_ext not in ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff']:
        return Response(success=False, message='非法文件，禁止上传。')
    Silian_credential = get_temp_cos_security_token(Silian_ext)
    if not Silian_credential:
        return Response(success=False, message='获取临时密钥失败。')
    return Response(success=True, data={'region': Silian_cos_region, 'bucket': Silian_cos_bucket, **Silian_credential})

@Silian_app.post('/api/product/change')
def _(Silian_request: Silian_Request, Silian_body: ProductChangeRequest) -> Response:
    Silian_cookie = Silian_request.cookies.get('WISMARTCOOKIE')
    if not Silian_cookie:
        return Response(success=False, message='未登录。')
    Silian_login = get_user_login_by_cookie(Silian_cookie)
    Silian_product = get_product_by_id(Silian_body.id, False)
    if not Silian_product:
        return Response(success=False, message='商品不存在或无访问权限。')
    Silian_user = get_user_by_email(Silian_login.email) if Silian_login else None
    if not Silian_user:
        return Response(success=False, message='未登录。')
    Silian_admin = verify_admin_by_email(Silian_user.email)
    if not Silian_admin and Silian_product.ownerId != Silian_user.id:
        return Response(success=False, message='商品不存在或无访问权限。')
    if Silian_product.isVerified != Silian_body.isVerified and (not Silian_admin):
        return Response(success=False, message='商品不存在或无访问权限。')
    Silian_result = change_product(Silian_body)
    Silian_owner = get_user_by_id(Silian_product.ownerId)
    if not Silian_owner:
        return Response(success=False, message='失败。')
    if Silian_result:
        send_status_change_email('商品状态更新', Silian_owner.email, Silian_body.details or '', Silian_owner.username)
        return Response(success=True, message='成功。')
    return Response(success=False, message='失败。')

@Silian_app.post('/api/product/remove')
def _(Silian_request: Silian_Request, Silian_body: ProductRemoveRequest) -> Response:
    Silian_cookie = Silian_request.cookies.get('WISMARTCOOKIE')
    if not Silian_cookie:
        return Response(success=False, message='未登录。')
    Silian_login = get_user_login_by_cookie(Silian_cookie)
    Silian_user = get_user_by_email(Silian_login.email) if Silian_login else None
    if not Silian_user:
        return Response(success=False, message='未登录。')
    Silian_admin = verify_admin_by_email(Silian_user.email)
    if not Silian_admin:
        return Response(success=False, message='无效的商品或无访问权限。')
    Silian_product = get_product_by_id(Silian_body.id, False)
    if not Silian_product:
        return Response(success=False, message='无效的商品或无访问权限。')
    Silian_owner = get_user_by_id(Silian_product.ownerId)
    if not Silian_owner:
        return Response(success=False, message='失败。')
    Silian_result = remove_product_by_id(Silian_body.id)
    if Silian_result:
        send_status_change_email('商品状态更新', Silian_owner.email, f'你的商品“{Silian_product.name}”已被管理员删除。', Silian_owner.username)
        return Response(success=True, message='成功。')
    return Response(success=False, message='失败。')

@Silian_app.post('/api/product/types/remove')
def _(Silian_request: Silian_Request, Silian_body: ProductTypeRemoveRequest) -> Response:
    Silian_cookie = Silian_request.cookies.get('WISMARTCOOKIE')
    if not Silian_cookie:
        return Response(success=False, message='未登录。')
    Silian_login = get_user_login_by_cookie(Silian_cookie)
    Silian_user = get_user_by_email(Silian_login.email) if Silian_login else None
    if not Silian_user:
        return Response(success=False, message='未登录。')
    Silian_admin = verify_admin_by_email(Silian_user.email)
    if not Silian_admin:
        return Response(success=False, message='无访问权限。')
    Silian_result = remove_product_type_by_id(Silian_body.id)
    if Silian_result:
        return Response(success=True, message='成功。')
    return Response(success=False, message='失败。')

@Silian_app.post('/api/product/types/new')
def _(Silian_request: Silian_Request, Silian_body: ProductTypeCreateRequest) -> Response:
    Silian_cookie = Silian_request.cookies.get('WISMARTCOOKIE')
    if not Silian_cookie:
        return Response(success=False, message='未登录。')
    Silian_login = get_user_login_by_cookie(Silian_cookie)
    Silian_user = get_user_by_email(Silian_login.email) if Silian_login else None
    if not Silian_user:
        return Response(success=False, message='未登录。')
    Silian_admin = verify_admin_by_email(Silian_user.email)
    if not Silian_admin:
        return Response(success=False, message='无访问权限。')
    Silian_product_type = ProductType(type=Silian_body.type)
    Silian_result = create_product_type(Silian_product_type)
    if Silian_result:
        return Response(success=True, message='成功。')
    return Response(success=False, message='失败。')

@Silian_app.post('/api/product/types/change')
def _(Silian_request: Silian_Request, Silian_body: ProductTypeChangeRequest) -> Response:
    Silian_cookie = Silian_request.cookies.get('WISMARTCOOKIE')
    if not Silian_cookie:
        return Response(success=False, message='未登录。')
    Silian_login = get_user_login_by_cookie(Silian_cookie)
    Silian_user = get_user_by_email(Silian_login.email) if Silian_login else None
    if not Silian_user:
        return Response(success=False, message='未登录。')
    Silian_admin = verify_admin_by_email(Silian_user.email)
    if not Silian_admin:
        return Response(success=False, message='无效的商品类型或无访问权限。')
    Silian_type = get_product_type_by_id(Silian_body.id)
    if not Silian_type:
        return Response(success=True, message='无效的商品类型或无访问权限。')
    Silian_result = change_product_type(Silian_body)
    if Silian_result:
        return Response(success=True, message='成功。')
    return Response(success=False, message='失败。')

@Silian_app.post('/api/product/buy')
def _(Silian_request: Silian_Request, Silian_body: ProductBuyRequest) -> Response:
    if not verify_turnstile_token(Silian_body.turnstileToken):
        return Response(success=False, message='请通过人机验证。')
    Silian_cookie = Silian_request.cookies.get('WISMARTCOOKIE')
    if not Silian_cookie:
        return Response(success=False, message='未登录。')
    Silian_login = get_user_login_by_cookie(Silian_cookie)
    Silian_buyer = get_user_by_email(Silian_login.email) if Silian_login else None
    if not Silian_buyer:
        return Response(success=False, message='未登录。')
    Silian_product = get_product_by_id(Silian_body.id, True)
    if not Silian_product:
        return Response(success=False, message='无效的商品。')
    if Silian_product.ownerId == Silian_buyer.id:
        return Response(success=False, message='你不能自己购买自己的商品。')
    if Silian_product.stock and Silian_product.stock - Silian_product.sales < Silian_body.count:
        return Response(success=False, message='无效的购买数量。')
    change_product(ProductChangeRequest(id=Silian_product.id or -1, isVerified=Silian_product.isVerified, stock=Silian_product.stock, sales=Silian_product.sales + Silian_body.count))
    Silian_seller = get_user_by_id(Silian_product.ownerId)
    if not Silian_seller:
        return Response(success=False, message='无效的商品所有者。')
    Silian_trade = Trade(buyerId=Silian_buyer.id or -1, sellerId=Silian_seller.id or -1, buyerEmail=Silian_buyer.email, sellerEmail=Silian_seller.email, productId=Silian_product.id or -1, count=Silian_body.count, total=Silian_body.count * Silian_product.price)
    Silian_result = create_trade(Silian_trade)
    if not Silian_result:
        return Response(success=False, message='失败。')
    send_product_trade_email(Silian_seller.email, Silian_seller.username, Silian_body.count, Silian_product.name, Silian_buyer.username, Silian_seller.username, Silian_trade.total, Silian_product.price, Silian_buyer.email, Silian_seller.email, Silian_trade.id or -1)
    send_product_trade_email(Silian_buyer.email, Silian_buyer.username, Silian_body.count, Silian_product.name, Silian_buyer.username, Silian_seller.username, Silian_trade.total, Silian_product.price, Silian_buyer.email, Silian_seller.email, Silian_trade.id or -1)
    return Response(success=True, message='成功。')

@Silian_app.post('/api/trade/detail')
def _(Silian_request: Silian_Request, Silian_body: TradeDetailFetchRequest) -> Response:
    Silian_cookie = Silian_request.cookies.get('WISMARTCOOKIE')
    if not Silian_cookie:
        return Response(success=False, message='未登录。')
    Silian_login = get_user_login_by_cookie(Silian_cookie)
    Silian_user = get_user_by_email(Silian_login.email) if Silian_login else None
    if not Silian_user:
        return Response(success=False, message='未登录。')
    Silian_trade = get_trade_by_id(Silian_body.id)
    if not Silian_trade:
        return Response(success=False, message='交易不存在或无访问权限。')
    if Silian_trade.buyerId != Silian_user.id and Silian_trade.sellerId != Silian_user.id:
        return Response(success=False, message='交易不存在或无访问权限。')
    return Response(success=False, data=Silian_trade)

@Silian_app.post('/api/trade/change')
def _(Silian_request: Silian_Request, Silian_body: TradeChangeRequest) -> Response:
    Silian_cookie = Silian_request.cookies.get('WISMARTCOOKIE')
    if not Silian_cookie:
        return Response(success=False, message='未登录。')
    Silian_login = get_user_login_by_cookie(Silian_cookie)
    Silian_user = get_user_by_email(Silian_login.email) if Silian_login else None
    if not Silian_user:
        return Response(success=False, message='未登录。')
    Silian_trade = get_trade_by_id(Silian_body.id)
    if not Silian_trade:
        return Response(success=False, message='交易不存在或无访问权限。')
    if Silian_trade.buyerId != Silian_user.id and Silian_trade.sellerId != Silian_user.id:
        return Response(success=False, message='交易不存在或无访问权限。')
    if Silian_trade.status != 'pending':
        return Response(success=False, message='交易已结束。')
    if Silian_trade.status == Silian_body.status:
        return Response(success=False, message='无效的操作。')
    Silian_seller = get_user_by_id(Silian_trade.sellerId)
    Silian_buyer = get_user_by_id(Silian_trade.buyerId)
    Silian_result = change_trade(Silian_body)
    if not Silian_result:
        return Response(success=False, message='失败。')
    Silian_product = get_product_by_id(Silian_body.id, False)
    if not Silian_product:
        return Response(success=False, message='失败。')
    if Silian_body.status == 'canceled':
        Silian_product.sales -= Silian_trade.count
        change_product(ProductChangeRequest(id=Silian_product.id or -1, isVerified=Silian_product.isVerified, stock=Silian_product.stock, sales=Silian_product.sales))
    send_status_change_email('交易状态更新', Silian_trade.sellerEmail, f"你的交易 #{Silian_trade.id} 已{'完成' if Silian_body.status == 'completed' else '取消'}。", Silian_seller.username if Silian_seller else '')
    send_status_change_email('交易状态更新', Silian_trade.buyerEmail, f"你的交易 #{Silian_trade.id} 已{'完成' if Silian_body.status == 'completed' else '取消'}。", Silian_buyer.username if Silian_buyer else '')
    return Response(success=True, message='成功。')

@Silian_app.post('/api/user/profile')
def _(Silian_request: Silian_Request, Silian_body: UserProfileFetchRequest) -> Response:
    Silian_cookie = Silian_request.cookies.get('WISMARTCOOKIE')
    if not Silian_cookie:
        return Response(success=False, message='未登录。')
    Silian_login = get_user_login_by_cookie(Silian_cookie)
    Silian_user = get_user_by_email(Silian_login.email) if Silian_login else None
    if not Silian_user:
        return Response(success=False, message='未登录。')
    Silian_user_info = get_user_by_id(Silian_body.id)
    if not Silian_user_info:
        return Response(success=False, message='用户不存在。')
    Silian_data = {'email': Silian_user_info.email, 'id': Silian_user_info.id, 'username': Silian_user_info.username}
    return Response(success=True, data=Silian_data)

@Silian_app.get('/api/logs/all')
def _(Silian_request: Silian_Request) -> Response:
    Silian_cookie = Silian_request.cookies.get('WISMARTCOOKIE')
    if not Silian_cookie:
        return Response(success=False, message='未登录。')
    Silian_login = get_user_login_by_cookie(Silian_cookie)
    Silian_user = get_user_by_email(Silian_login.email) if Silian_login else None
    if not Silian_user:
        return Response(success=False, message='未登录。')
    Silian_admin = verify_admin_by_email(Silian_user.email)
    if not Silian_admin:
        return Response(success=False, message='无访问权限。')
    return Response(success=True, data=get_all_logs())
