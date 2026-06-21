from fastapi import APIRouter, Query, Depends, HTTPException
from pydantic import EmailStr
from typing import Annotated, Optional
from app.dependencies import get_mail, get_session
from fastapi_mail import FastMail, MessageSchema, MessageType
from app.models import AsyncSession
import string
import random
from aiosmtplib import SMTPResponseException
from app.repository.user_repo import EmailCodeRepository, User, UserRepository
from app.schemas import ResponseOut
from app.schemas.user import RegisterIn, UserCreateSchema, LoginIn, LoginOut, UserSchema
from app.core.auth import AuthHandler


router = APIRouter(prefix="/api/auth", tags=["user"])

auth_handler = AuthHandler()


@router.get("/code", response_model=ResponseOut)
async def get_email_code(
    email: Annotated[EmailStr, Query(...)],
    mail: FastMail = Depends(get_mail),
    session: AsyncSession = Depends(get_session),
):
    source = string.digits * 4
    code = "".join(random.sample(source, 4))
    
    email_code_repo = EmailCodeRepository(session=session)
    await email_code_repo.create(str(email), code)
    
    message = MessageSchema(
        subject="【NiiView】注册验证码",
        recipients=[email],
        body=f"您的验证码为：{code}，五分钟有效！",
        subtype=MessageType.plain
    )
    try:
        await mail.send_message(message)
    except SMTPResponseException as e:
        if e.code == -1 and b"\x00\x00\x00" in str(e).encode():
            print("⚠️ 忽略 QQ 邮箱 SMTP 关闭阶段的非标准响应（邮件已成功发送）")
        else:
            raise HTTPException(500, detail="邮件发送失败！")
    except Exception:
        raise HTTPException(500, detail="邮件发送失败！")
    return ResponseOut()


@router.post("/register", response_model=ResponseOut)
async def register(
    data: RegisterIn,
    session: AsyncSession = Depends(get_session),
):
    user_repo = UserRepository(session=session)
    email_exist = await user_repo.email_is_exist(email=str(data.email))
    if email_exist:
        raise HTTPException(400, detail="该邮箱已经存在！")
    email_code_repo = EmailCodeRepository(session=session)
    email_code_match = await email_code_repo.check_email_code(email=str(data.email), code=str(data.code))
    if not email_code_match:
        raise HTTPException(400, detail='邮箱或验证码错误！')
    try:
        await user_repo.create(UserCreateSchema(email=str(data.email), password=data.password))
    except Exception as e:
        raise HTTPException(500, detail=str(e))
    return ResponseOut()


@router.post('/login', response_model=LoginOut)
async def login(
    data: LoginIn,
    session: AsyncSession = Depends(get_session),
):
    user_repo = UserRepository(session=session)
    user: Optional[User] = await user_repo.get_by_email(str(data.email))
    if not user:
        raise HTTPException(400, detail="该用户不存在！")
    if not user.check_password(data.password):
        raise HTTPException(400, detail="邮箱或密码错误！")
    tokens = auth_handler.encode_login_token(user.id)
    return LoginOut(
        user=UserSchema(id=user.id, email=user.email),
        token=tokens['access_token']
    )