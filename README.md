# Coffee Order AI Chatbot (DB 연동 버전)

FastAPI + OpenAI + PyTorch 기반 커피 주문 챗봇 예제입니다.
기존 챗봇 구조를 유지하면서, `fastapi_board_mysql_project`를 참고하여
**회원가입/로그인**과 **회원·메뉴·주문·결제 정보의 DB 저장**을 SQLAlchemy ORM으로 구현했습니다.

## 주요 기능

- PyTorch 간단 의도 분류 모델 (기존 유지)
- OpenAI ChatGPT 자연어 응답 생성 (기존 유지)
- **회원가입 / 로그인 (JWT 토큰 인증)**
- **회원정보 · 메뉴정보 · 주문내역 · 결제정보 DB 저장 (SQLAlchemy ORM)**
- **메뉴 / 주문 / 결제 CRUD 서비스 계층 구현**
- 커피 메뉴 추천, 장바구니 담기, 데모 결제, 주문내역 조회
- HTML/CSS/JavaScript 기반 웹 UI (로그인·주문내역 화면 추가)

## 프로젝트 구조

```
app/
├── main.py            # FastAPI 시작점 (테이블 생성/시드, 라우터 등록, 챗봇 엔드포인트)
├── database.py        # SQLAlchemy 엔진/세션/Base (MySQL, 미설정 시 SQLite 자동)
├── models.py          # ORM 모델: User, Menu, Order, OrderItem, Payment
├── schemas.py         # Pydantic 스키마 (챗봇 + 회원/메뉴/주문/결제 CRUD)
├── security.py        # 비밀번호 해싱, JWT 생성/검증, 로그인 사용자 확인
├── menu_data.py       # 초기 메뉴 시드 데이터 (기존 유지)
├── order_service.py   # 주문 관련 NLP 헬퍼 (온도/수량 추출, 메뉴 검색)
├── openai_service.py  # OpenAI 응답 생성 (기존 유지)
├── torch_model.py     # PyTorch 의도 분류 (기존 유지)
├── services/          # DB CRUD 서비스 계층
│   ├── user_service.py
│   ├── menu_service.py
│   ├── order_service.py
│   └── payment_service.py
├── routers/           # 기능별 API 라우터
│   ├── auth.py        # /auth : 회원가입, 로그인, 내 정보
│   ├── menu.py        # /api/menu : 메뉴 CRUD
│   └── order.py       # /api/orders : 장바구니, 결제, 주문내역
├── static/            # app.js, style.css
└── templates/         # index.html
```

## 실행 방법

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload
# 또는: python run.py
```

브라우저에서 접속합니다.

```text
http://127.0.0.1:8001
```

Swagger 문서: `http://127.0.0.1:8001/docs`

## 데이터베이스 설정

`.env` 파일의 `DATABASE_URL`을 지정하면 MySQL을 사용합니다.

```text
DATABASE_URL=mysql+pymysql://root:1234@localhost:3306/coffee_chatbot_db?charset=utf8mb4
```

MySQL을 사용할 경우 먼저 데이터베이스를 생성합니다.

```bash
mysql -u root -p < mysql_init.sql
```

`DATABASE_URL`을 지정하지 않으면 별도 설치 없이 로컬 SQLite 파일(`coffee_chatbot.db`)이
자동으로 사용됩니다. 테이블과 기본 메뉴는 앱 시작 시 자동으로 생성·시드됩니다.

## OpenAI API 키 설정

`.env` 파일에 API 키를 입력합니다. 없으면 로컬 fallback 메시지로 동작합니다.

```text
OPENAI_API_KEY=sk-your-openai-api-key
OPENAI_MODEL=gpt-4o-mini
```

## 주요 API

| 메서드 | 경로 | 설명 | 인증 |
|--------|------|------|------|
| POST | /auth/signup | 회원가입 | - |
| POST | /auth/login | 로그인 (JWT 발급) | - |
| GET | /auth/me | 내 정보 | 필요 |
| GET | /api/menu | 메뉴 목록 | - |
| POST/PUT/DELETE | /api/menu | 메뉴 등록/수정/삭제 | 필요 |
| POST | /api/chat | 챗봇 대화·추천 | 선택 |
| GET | /api/orders/cart | 장바구니 조회 | 필요 |
| POST | /api/orders/cart/add | 장바구니 담기 | 필요 |
| POST | /api/orders/cart/clear | 장바구니 비우기 | 필요 |
| POST | /api/orders/checkout | 결제(주문·결제 저장) | 필요 |
| GET | /api/orders | 주문내역 목록 | 필요 |
| GET | /api/orders/{id} | 주문 상세 | 필요 |

## 데이터 모델 관계

- User 1 : N Order (회원은 여러 주문을 가짐)
- Order 1 : N OrderItem (주문은 여러 항목을 가짐)
- Order 1 : 1 Payment (주문 1건에 결제 1건)
- Menu 1 : N OrderItem (메뉴는 여러 주문 항목에 담김)
- 장바구니는 `status="cart"` 인 주문으로 관리되며, 결제 시 `status="paid"`로 전환되어 주문내역이 됩니다.

## 인증 참고

- 비밀번호는 bcrypt로 해시하여 저장합니다.
- `passlib==1.7.4`와의 호환을 위해 `bcrypt==4.0.1`을 함께 고정했습니다.
- 로그인 시 JWT 액세스 토큰을 발급하며, 보호된 API는 `Authorization: Bearer <token>` 헤더가 필요합니다.
