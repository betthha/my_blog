import json
import os
from datetime import datetime
from typing import Any

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

app = FastAPI(title="Blog API")
templates = Jinja2Templates(directory="templates")


class UserCreate(BaseModel):
    email: str
    login: str
    password: str


class UserResponse(BaseModel):
    id: int
    email: str
    login: str
    created_at: datetime
    updated_at: datetime


class PostCreate(BaseModel):
    title: str
    content: str
    author_id: int


class PostResponse(BaseModel):
    id: int
    author_id: int
    title: str
    content: str
    created_at: datetime
    updated_at: datetime


class CommentCreate(BaseModel):
    post_id: int
    user_id: int
    content: str


class CategoryCreate(BaseModel):
    name: str
    description: str | None = None


class FavoriteCreate(BaseModel):
    user_id: int
    post_id: int


class SubscriptionCreate(BaseModel):
    subscriber_id: int
    target_user_id: int


users_db: dict[int, dict] = {}
posts_db: dict[int, dict] = {}
next_user_id = 1
next_post_id = 1

DATA_FILE = "data.json"


def save_data() -> None:
    data = {
        "users": users_db,
        "posts": posts_db,
        "next_user_id": next_user_id,
        "next_post_id": next_post_id,
    }
    with open(DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(data, file, default=str, ensure_ascii=False, indent=2)


def load_data() -> None:
    global users_db, posts_db, next_user_id, next_post_id
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, encoding="utf-8") as file:
            data = json.load(file)

            users_db = {}
            for user_id_str, user in data.get("users", {}).items():
                user_id = int(user_id_str)
                users_db[user_id] = user

            posts_db = {}
            for post_id_str, post in data.get("posts", {}).items():
                post_id = int(post_id_str)
                posts_db[post_id] = post

            next_user_id = data.get("next_user_id", 1)
            next_post_id = data.get("next_post_id", 1)

            for user in users_db.values():
                if isinstance(user.get("created_at"), str):
                    user["created_at"] = datetime.fromisoformat(
                        user["created_at"].replace("Z", "+00:00")
                    )
                if isinstance(user.get("updated_at"), str):
                    user["updated_at"] = datetime.fromisoformat(
                        user["updated_at"].replace("Z", "+00:00")
                    )

            for post in posts_db.values():
                if isinstance(post.get("created_at"), str):
                    post["created_at"] = datetime.fromisoformat(
                        post["created_at"].replace("Z", "+00:00")
                    )
                if isinstance(post.get("updated_at"), str):
                    post["updated_at"] = datetime.fromisoformat(
                        post["updated_at"].replace("Z", "+00:00")
                    )


load_data()


def validate_user_data(email: str, login: str, password: str) -> list[str]:
    errors = []
    if not email or "@" not in email:
        errors.append("Некорректный email")
    if not login or len(login) < 3:
        errors.append("Логин должен содержать минимум 3 символа")
    if not password or len(password) < 6:
        errors.append("Пароль должен содержать минимум 6 символов")
    for user in users_db.values():
        if user["email"] == email:
            errors.append("Пользователь с таким email уже существует")
        if user["login"] == login:
            errors.append("Пользователь с таким логином уже существует")
    return errors


def validate_post_data(title: str, content: str, author_id: int) -> list[str]:
    errors = []
    if not title or len(title.strip()) < 2:
        errors.append("Заголовок должен содержать минимум 2 символа")
    if not content or len(content.strip()) < 10:
        errors.append("Содержание должно содержать минимум 10 символов")
    if author_id not in users_db:
        errors.append("Автор не найден")
    return errors


@app.exception_handler(404)
async def not_found_exception_handler(request: Request, exc: HTTPException) -> Any:
    if request.url.path.startswith("/api/"):
        return JSONResponse(status_code=404, content={"detail": "Пост не найден"})
    else:
        return templates.TemplateResponse(
            "404.html", {"request": request}, status_code=404
        )


@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request) -> Any:
    sorted_posts = sorted(
        posts_db.values(), key=lambda x: x["created_at"], reverse=True
    )
    posts_with_authors = []
    for post in sorted_posts:
        author = users_db.get(post["author_id"])
        post_copy = post.copy()
        post_copy["author_login"] = author["login"] if author else "Неизвестный автор"
        posts_with_authors.append(post_copy)
    return templates.TemplateResponse(
        "index.html", {"request": request, "posts": posts_with_authors}
    )


@app.get("/posts/{post_id}", response_class=HTMLResponse)
async def read_post(request: Request, post_id: int) -> Any:
    post = posts_db.get(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Пост не найден")
    author = users_db.get(post["author_id"])
    return templates.TemplateResponse(
        "post_detail.html",
        {"request": request, "post": post, "author": author},
    )


@app.get("/create-post", response_class=HTMLResponse)
async def create_post_form(request: Request) -> Any:
    return templates.TemplateResponse(
        "create_post.html", {"request": request, "users": users_db.values()}
    )


@app.get("/edit-post/{post_id}", response_class=HTMLResponse)
async def edit_post_form(request: Request, post_id: int) -> Any:
    post = posts_db.get(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Пост не найден")
    return templates.TemplateResponse(
        "edit_post.html", {"request": request, "post": post}
    )


@app.get("/user/{user_id}", response_class=HTMLResponse)
async def user_profile(request: Request, user_id: int) -> Any:
    user = users_db.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    user_posts = [post for post in posts_db.values() if post["author_id"] == user_id]
    return templates.TemplateResponse(
        "user_profile.html",
        {"request": request, "user": user, "posts": user_posts},
    )


@app.post("/api/users/", response_model=UserResponse)
async def create_user(user_data: UserCreate) -> dict[str, object]:
    global next_user_id
    errors = validate_user_data(user_data.email, user_data.login, user_data.password)
    if errors:
        raise HTTPException(status_code=400, detail="; ".join(errors))
    now = datetime.now()
    user_id = next_user_id
    user = {
        "id": user_id,
        "email": user_data.email,
        "login": user_data.login,
        "password": user_data.password,
        "created_at": now,
        "updated_at": now,
    }
    users_db[user_id] = user
    next_user_id += 1
    save_data()
    return user


@app.get("/api/users/", response_model=list[UserResponse])
async def read_users() -> list[dict[str, object]]:
    return list(users_db.values())


@app.get("/api/users/{user_id}", response_model=UserResponse)
async def read_user(user_id: int) -> dict[str, object]:
    user = users_db.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    return user


@app.put("/api/users/{user_id}", response_model=UserResponse)
async def update_user(user_id: int, user_data: UserCreate) -> dict[str, object]:
    user = users_db.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    errors = []
    for uid, u in users_db.items():
        if uid != user_id:
            if u["email"] == user_data.email:
                errors.append("Пользователь с таким email уже существует")
            if u["login"] == user_data.login:
                errors.append("Пользователь с таким логином уже существует")
    if errors:
        raise HTTPException(status_code=400, detail="; ".join(errors))
    user["email"] = user_data.email
    user["login"] = user_data.login
    user["password"] = user_data.password
    user["updated_at"] = datetime.now()
    save_data()
    return user


@app.delete("/api/users/{user_id}")
async def delete_user(user_id: int) -> dict[str, str]:
    if user_id not in users_db:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    del users_db[user_id]
    posts_to_delete = [
        post_id for post_id, post in posts_db.items() if post["author_id"] == user_id
    ]
    for post_id in posts_to_delete:
        del posts_db[post_id]
    save_data()
    return {"message": "Пользователь удалён"}


@app.post("/api/posts/", response_model=PostResponse)
async def create_post(post_data: PostCreate) -> dict[str, object]:
    global next_post_id
    errors = validate_post_data(post_data.title, post_data.content, post_data.author_id)
    if errors:
        raise HTTPException(status_code=400, detail="; ".join(errors))
    now = datetime.now()
    post_id = next_post_id
    post = {
        "id": post_id,
        "author_id": post_data.author_id,
        "title": post_data.title,
        "content": post_data.content,
        "created_at": now,
        "updated_at": now,
    }
    posts_db[post_id] = post
    next_post_id += 1
    save_data()
    return post


@app.post("/posts/", response_class=RedirectResponse)
async def create_post_html(
    title: str = Form(...), content: str = Form(...), author_id: int = Form(...)
) -> RedirectResponse:
    errors = validate_post_data(title, content, author_id)
    if errors:
        return RedirectResponse("/create-post", status_code=303)
    global next_post_id
    now = datetime.now()
    post_id = next_post_id
    post = {
        "id": post_id,
        "author_id": author_id,
        "title": title,
        "content": content,
        "created_at": now,
        "updated_at": now,
    }
    posts_db[post_id] = post
    next_post_id += 1
    save_data()
    return RedirectResponse("/", status_code=303)


@app.post("/posts/{post_id}", response_class=RedirectResponse)
async def update_post_html(
    post_id: int, title: str = Form(...), content: str = Form(...)
) -> RedirectResponse:
    post = posts_db.get(post_id)
    if not post:
        return RedirectResponse("/", status_code=303)
    errors = validate_post_data(title, content, post["author_id"])
    if errors:
        return RedirectResponse(f"/edit-post/{post_id}", status_code=303)
    post["title"] = title
    post["content"] = content
    post["updated_at"] = datetime.now()
    save_data()
    return RedirectResponse(f"/posts/{post_id}", status_code=303)


@app.get("/api/posts/", response_model=list[PostResponse])
async def read_posts() -> list[dict[str, object]]:
    return list(posts_db.values())


@app.get("/api/posts/{post_id}", response_model=PostResponse)
async def read_post_api(post_id: int) -> dict[str, object]:
    post = posts_db.get(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Пост не найден")
    return post


@app.put("/api/posts/{post_id}", response_model=PostResponse)
async def update_post(post_id: int, post_data: PostCreate) -> dict[str, object]:
    post = posts_db.get(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Пост не найден")
    errors = validate_post_data(post_data.title, post_data.content, post_data.author_id)
    if errors:
        raise HTTPException(status_code=400, detail="; ".join(errors))
    post["title"] = post_data.title
    post["content"] = post_data.content
    post["author_id"] = post_data.author_id
    post["updated_at"] = datetime.now()
    save_data()
    return post


@app.delete("/api/posts/{post_id}")
async def delete_post(post_id: int) -> dict[str, str]:
    if post_id not in posts_db:
        raise HTTPException(status_code=404, detail="Пост не найден")
    del posts_db[post_id]
    save_data()
    return {"message": "Пост удалён"}


@app.get("/docs", response_class=RedirectResponse)
async def redirect_to_docs() -> RedirectResponse:
    return RedirectResponse("/docs")


@app.get("/redoc", response_class=RedirectResponse)
async def redirect_to_redoc() -> RedirectResponse:
    return RedirectResponse("/redoc")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8080)
