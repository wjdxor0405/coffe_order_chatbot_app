# app/main.py
# FastAPI 웹 서버의 시작점입니다.
# 기존 챗봇 UI/대화 기능은 유지하면서, DB(회원/메뉴/주문/결제) 기능을 통합했습니다.

from pathlib import Path  # 정적/템플릿 폴더 경로 계산을 위해 사용합니다.
from fastapi import FastAPI, Depends, Request  # FastAPI 앱, 의존성 주입, 요청 객체를 사용합니다.
from fastapi.staticfiles import StaticFiles  # 정적 파일(css, js) 서빙을 위해 사용합니다.
from fastapi.templating import Jinja2Templates  # HTML 템플릿 렌더링을 위해 사용합니다.
from sqlalchemy.orm import Session  # DB 세션 타입 힌트에 사용합니다.
from typing import Optional  # 선택적 로그인 사용자 타입 힌트에 사용합니다.

# DB 초기화에 필요한 Base/engine과 세션 의존성을 가져옵니다.
from app.database import Base, engine, get_db, SessionLocal
# ORM 모델을 임포트해야 create_all이 테이블을 인식합니다.
from app import models  # noqa: F401  # 테이블 등록을 위해 모델 모듈을 불러옵니다.
# 요청 스키마를 가져옵니다.
from app.schemas import ChatRequest
# NLP 헬퍼(온도/수량 추출, 메뉴 검색)를 가져옵니다.
from app.order_service import extract_quantity, extract_temperature, find_menus
# PyTorch 의도 분류 함수를 가져옵니다.
from app.torch_model import predict_intent
# OpenAI 응답 생성 함수를 가져옵니다.
from app.openai_service import generate_chat_answer, is_openai_ready
# 로그인 사용자(선택) 확인 의존성입니다.
from app.security import get_current_user_optional
# 메뉴 시드와 장바구니 조회 서비스를 가져옵니다.
from app.services import menu_service, order_service
from app.models import Menu, User  # 타입 힌트 및 직렬화에 사용합니다.
# 기능별 라우터를 가져옵니다.
from app.routers import auth, menu, order

# 현재 파일 기준으로 app 디렉터리 경로를 계산합니다.
BASE_DIR = Path(__file__).resolve().parent

# 앱 시작 시 ORM 모델 기준으로 테이블을 자동 생성합니다.(실습 편의용, 운영에서는 마이그레이션 권장)
Base.metadata.create_all(bind=engine)  # users, menus, orders, order_items, payments 테이블을 생성합니다.

# 앱 시작 시 메뉴 테이블이 비어 있으면 기본 메뉴(menu_data.py)를 DB에 넣습니다.
with SessionLocal() as _db:  # 시드용 임시 세션을 엽니다.
    _seeded = menu_service.seed_menus(_db)  # 기본 메뉴를 시드합니다.(이미 있으면 0)

# FastAPI 애플리케이션 객체를 생성합니다.
app = FastAPI(
    title="Coffee Order AI Chatbot",  # Swagger 문서 제목입니다.
    description="FastAPI + OpenAI + PyTorch 커피 주문 챗봇 (회원/메뉴/주문/결제 DB 저장)",  # 설명입니다.
    version="2.0.0",  # 버전입니다.
)

# CSS, JS 같은 정적 파일 경로를 /static URL에 연결합니다.
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

# HTML 템플릿 폴더를 설정합니다.
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

# 기능별 라우터를 앱에 등록합니다.
app.include_router(auth.router)  # /auth : 회원가입/로그인
app.include_router(menu.router)  # /api/menu : 메뉴 CRUD
app.include_router(order.router)  # /api/orders : 장바구니/주문/결제


def menu_to_dict(menu: Menu) -> dict:
    # Menu ORM 객체를 프론트엔드가 사용할 딕셔너리로 변환하는 보조 함수입니다.
    return {
        "id": menu.id,  # 메뉴 번호입니다.
        "name": menu.name,  # 메뉴 이름입니다.
        "category": menu.category,  # 카테고리입니다.
        "temperature": menu.temperature,  # 온도 옵션 목록입니다.
        "taste_tags": menu.taste_tags,  # 맛 태그 목록입니다.
        "description": menu.description,  # 설명입니다.
        "price": menu.price,  # 가격입니다.
    }


def cart_to_payload(cart) -> dict:
    # 장바구니 주문(Order)을 프론트엔드용 payload로 변환합니다.
    items = [  # 장바구니 항목들을 딕셔너리 목록으로 변환합니다.
        {
            "menu_id": item.menu_id,  # 메뉴 번호입니다.
            "name": item.name,  # 메뉴 이름입니다.
            "temperature": item.temperature,  # 온도입니다.
            "quantity": item.quantity,  # 수량입니다.
            "price": item.price,  # 단가입니다.
            "subtotal": item.subtotal,  # 소계입니다.
            "option_note": item.option_note,  # 옵션 메모입니다.
        }
        for item in cart.items
    ]
    return {"cart": items, "total": cart.total_price}  # 항목 목록과 총액을 반환합니다.


# 루트 페이지를 렌더링하는 엔드포인트입니다.
@app.get("/")
def home(request: Request):
    # index.html 템플릿에 요청 객체와 제목을 전달하여 화면을 반환합니다.
    return templates.TemplateResponse("index.html", {"request": request, "app_title": "Coffee Order AI"})


# 서버 상태와 OpenAI 키 설정 상태를 확인하는 엔드포인트입니다.
@app.get("/api/health")
def health():
    # 서버 상태와 OpenAI 준비 여부를 JSON으로 반환합니다.
    return {"status": "ok", "openai_ready": is_openai_ready()}


# 챗봇 대화 처리 엔드포인트입니다.(비로그인도 대화/추천은 가능, 장바구니는 로그인 필요)
@app.post("/api/chat")
def chat(
    request_data: ChatRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    message = request_data.message  # 사용자 메시지를 변수에 저장합니다.
    intent, confidence = predict_intent(message)  # PyTorch 모델로 사용자 의도를 예측합니다.
    recommendations = find_menus(db, message, top_k=request_data.top_k)  # DB에서 추천 메뉴를 검색합니다.
    temperature = extract_temperature(message)  # 메시지에서 온도 옵션을 추출합니다.
    quantity = extract_quantity(message)  # 메시지에서 수량을 추출합니다.

    # 로그인한 경우 회원의 장바구니를, 아니면 빈 장바구니를 사용합니다.
    if current_user:  # 로그인 상태이면 DB에서 장바구니를 가져옵니다.
        cart = order_service.get_cart(db, current_user)  # 회원 장바구니 주문을 조회합니다.
        cart_payload = cart_to_payload(cart)  # 프론트엔드용으로 변환합니다.
    else:  # 비로그인 상태이면 빈 장바구니를 반환합니다.
        cart_payload = {"cart": [], "total": 0}

    rec_dicts = [menu_to_dict(m) for m in recommendations]  # 추천 메뉴를 딕셔너리로 변환합니다.

    # OpenAI에 전달할 시스템 분석 내용을 만듭니다.
    system_context = (
        f"예측 의도: {intent}\n"
        f"신뢰도: {confidence:.2f}\n"
        f"추천 메뉴: {', '.join(m['name'] for m in rec_dicts)}\n"
        f"온도 옵션: {temperature}\n"
        f"수량: {quantity}\n"
        f"장바구니 합계: {cart_payload['total']}원"
    )
    ai_message = generate_chat_answer(message, system_context)  # 자연어 답변을 생성합니다.

    # 주문 의도이고 추천 메뉴가 있으면 담기 안내를 덧붙입니다.
    if intent == "order" and rec_dicts:
        if current_user:  # 로그인 상태면 담기 버튼 안내를 합니다.
            ai_message += f"\n\n'{rec_dicts[0]['name']}' 메뉴를 장바구니에 담으려면 추천 카드의 담기 버튼을 눌러주세요."
        else:  # 비로그인 상태면 로그인 안내를 합니다.
            ai_message += "\n\n장바구니에 담으려면 먼저 로그인해 주세요."

    return {
        "message": ai_message,  # AI 답변입니다.
        "intent": intent,  # 예측 의도입니다.
        "confidence": round(confidence, 3),  # 신뢰도입니다.
        "recommendations": rec_dicts,  # 추천 메뉴 목록입니다.
        "temperature": temperature,  # 추출한 온도입니다.
        "quantity": quantity,  # 추출한 수량입니다.
        "cart": cart_payload["cart"],  # 장바구니 항목입니다.
        "total": cart_payload["total"],  # 장바구니 총액입니다.
        "authenticated": current_user is not None,  # 로그인 여부입니다.
    }
