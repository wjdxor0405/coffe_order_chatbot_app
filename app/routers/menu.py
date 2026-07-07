# app/routers/menu.py
# 메뉴(Menu) CRUD API를 정의하는 라우터 파일입니다.
# 조회는 누구나 가능하고, 등록/수정/삭제는 로그인한 회원만 가능합니다.

from typing import List  # 목록 응답 타입 힌트에 사용합니다.
from fastapi import APIRouter, Depends, HTTPException, status  # 라우터, 의존성 주입, 오류 응답에 사용합니다.
from sqlalchemy.orm import Session  # DB 세션 타입 힌트에 사용합니다.
from app.database import get_db  # DB 세션을 주입받기 위해 사용합니다.
from app.models import User  # 로그인 사용자 타입 힌트에 사용합니다.
from app.schemas import MenuCreate, MenuResponse, MenuUpdate  # 메뉴 요청/응답 스키마입니다.
from app.security import get_current_user  # 로그인 사용자 확인 의존성 함수입니다.
from app.services import menu_service  # 메뉴 DB 서비스 계층입니다.

router = APIRouter(prefix="/api/menu", tags=["메뉴"])  # /api/menu로 시작하는 메뉴 API 그룹을 만듭니다.


@router.get("", response_model=List[MenuResponse])
def get_menus(db: Session = Depends(get_db)):
    # 판매 중인 메뉴 전체 목록을 조회하는 API입니다.(비로그인 허용)
    return menu_service.list_menus(db, only_active=True)  # 판매 중인 메뉴 목록을 반환합니다.


@router.get("/{menu_id}", response_model=MenuResponse)
def get_menu(menu_id: int, db: Session = Depends(get_db)):
    # 단일 메뉴 상세 조회 API입니다.
    menu = menu_service.get_menu(db, menu_id)  # 메뉴 번호로 메뉴를 조회합니다.
    if not menu:  # 메뉴가 없으면 404 오류를 반환합니다.
        raise HTTPException(status_code=404, detail="메뉴를 찾을 수 없습니다.")  # 존재하지 않는 메뉴 오류입니다.
    return menu  # 조회된 메뉴를 반환합니다.


@router.post("", response_model=MenuResponse, status_code=status.HTTP_201_CREATED)
def create_menu(menu_data: MenuCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # 새 메뉴를 등록하는 API입니다.(로그인 필요)
    return menu_service.create_menu(db, menu_data)  # 생성된 메뉴를 반환합니다.


@router.put("/{menu_id}", response_model=MenuResponse)
def update_menu(
    menu_id: int, menu_data: MenuUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    # 기존 메뉴를 수정하는 API입니다.(로그인 필요)
    menu = menu_service.update_menu(db, menu_id, menu_data)  # 메뉴를 부분 수정합니다.
    if not menu:  # 수정 대상이 없으면 404 오류를 반환합니다.
        raise HTTPException(status_code=404, detail="메뉴를 찾을 수 없습니다.")  # 존재하지 않는 메뉴 오류입니다.
    return menu  # 수정된 메뉴를 반환합니다.


@router.delete("/{menu_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_menu(menu_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # 메뉴를 삭제하는 API입니다.(로그인 필요)
    deleted = menu_service.delete_menu(db, menu_id)  # 메뉴 삭제를 시도합니다.
    if not deleted:  # 삭제 대상이 없으면 404 오류를 반환합니다.
        raise HTTPException(status_code=404, detail="메뉴를 찾을 수 없습니다.")  # 존재하지 않는 메뉴 오류입니다.
    return None  # 204 응답은 본문을 반환하지 않습니다.
