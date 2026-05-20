from fastapi import FastAPI, HTTPException, Response, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, EmailStr, conint, constr
from typing import Optional
from itertools import count
from threading import Lock

app = FastAPI()

# --- Задание 10.1: Пользовательские исключения ---

class CustomExceptionA(Exception):
    def __init__(self, message: str):
        self.message = message

class CustomExceptionB(Exception):
    def __init__(self, message: str):
        self.message = message

class ErrorResponse(BaseModel):
    error_code: int
    message: str

@app.exception_handler(CustomExceptionA)
async def custom_exception_a_handler(request: Request, exc: CustomExceptionA):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=ErrorResponse(error_code=400, message=exc.message).model_dump(),
    )

@app.exception_handler(CustomExceptionB)
async def custom_exception_b_handler(request: Request, exc: CustomExceptionB):
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content=ErrorResponse(error_code=404, message=exc.message).model_dump(),
    )

@app.get("/trigger-a", response_model=ErrorResponse)
def trigger_a():
    raise CustomExceptionA("Это ошибка условия (CustomExceptionA)")

@app.get("/trigger-b", response_model=ErrorResponse)
def trigger_b():
    raise CustomExceptionB("Ресурс не найден (CustomExceptionB)")

# --- Задание 10.2: Валидация и обработка RequestValidationError ---

class UserValidation(BaseModel):
    username: str
    age: conint(gt=18)
    email: EmailStr
    password: constr(min_length=8, max_length=16)
    phone: Optional[str] = 'Unknown'

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": "Ошибка валидации входных данных", "errors": exc.errors()},
    )

@app.post("/validate-user")
def validate_user(user: UserValidation):
    return {"message": "Успешно", "data": user}

# --- Задание 11.2: CRUD операции для асинхронных тестов ---

db: dict[int, dict] = {}
_id_seq = count(start=1)
_id_lock = Lock()

def next_user_id() -> int:
    with _id_lock:
        return next(_id_seq)

class UserIn(BaseModel):
    username: str
    age: int

class UserOut(BaseModel):
    id: int
    username: str
    age: int

@app.post("/users", response_model=UserOut, status_code=201)
def create_user(user: UserIn):
    user_id = next_user_id()
    db[user_id] = user.model_dump()
    return {"id": user_id, **db[user_id]}

@app.get("/users/{user_id}", response_model=UserOut)
def get_user(user_id: int):
    if user_id not in db:
        raise HTTPException(status_code=404, detail="User not found")
    return {"id": user_id, **db[user_id]}

@app.delete("/users/{user_id}", status_code=204)
def delete_user(user_id: int):
    if db.pop(user_id, None) is None:
        raise HTTPException(status_code=404, detail="User not found")
    return Response(status_code=204)