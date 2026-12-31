import logging
from fastapi.security import OAuth2PasswordRequestForm
from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas import ApplicationCreate, ApplicationResponse, ApplicationDelete, ApplicationUpdate, UserCreate,UserResponse
from app.models import Application, User
from app.security import hash_password, verify_password, create_access_token, get_current_user
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

logger = logging.getLogger(__name__)

app = FastAPI(
    title="CareerOS API",
    description="Backend API for managing and tracking job applications.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5500"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.exception("Unhandled application exception")

    return JSONResponse(
        status_code= 500,
        content ={"detail": "Internal server error"}
    )



@app.get("/", tags=["System"])
def home():
    return {
        "service": "CareerOS API",
        "status": "running",
        "version": "0.1.0",
    }

@app.post("/login")
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(
        (User.email == form_data.username) | (User.username == form_data.username)
    ).first()

    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username/email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(data={"sub": str(user.id)})
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/users/register",response_model=UserResponse,status_code=201)
def User_Register(user : UserCreate, db: Session = Depends(get_db) ):
    check_field = db.query(User).filter(
        (User.email == user.email) |
        (User.username == user.username)
    ).first()
    if check_field is not None:
        raise HTTPException(
            status_code =  409 ,
            detail = "email or username is already exists "
        )
    hashed_password = hash_password(user.password)

    new_user = User(
        username=user.username,
        email=user.email,
        hashed_password=hashed_password
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@app.post("/applications", response_model=ApplicationResponse, status_code=201)
def create_application(
    application: ApplicationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    new_application = Application(
        company=application.company,
        position=application.position,
        status=application.status.value,
        user_id=current_user.id,  # Enforced server-side from verified JWT
    )

    db.add(new_application)
    db.commit()
    db.refresh(new_application)

    return new_application


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "CareerOS API",
        "version": "0.1.0"
    }


@app.get("/applications", response_model=list[ApplicationResponse])
def get_applications(
    company: str | None = None,
    position: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db)):

    query = db.query(Application)
    if company is not None:
        company = company.strip()
        if company:
            query = query.filter(Application.company.ilike(f"%{company}%"))
    if position is not None:
        position = position.strip()
        if position:
            query = query.filter(Application.position.ilike(f"%{position}%"))
    if status is not None:
        status = status.strip()
        if status:
            query = query.filter(Application.status.ilike(status))

    applications = query.all()
    return applications 

@app.get("/applications/{application_id}" , response_model=ApplicationResponse)
def get_application(application_id : int, db: Session = Depends(get_db)):
    application = db.get(Application,application_id)
    if application is None:
        raise HTTPException(
            status_code = 404,
            detail=" application not found "
            )
    return application

@app.put("/applications/{application_id}", response_model=ApplicationCreate)
def update_application(application_id :int , data: ApplicationCreate,db:Session=Depends(get_db)):
    application =  db.get(Application,application_id)
    if application is None :
        raise HTTPException(
            status_code= 404, 
            detail= "application not found"
        )
    application.company= data.company
    application.position= data.position
    application.status= data.status

    db.commit()
    db.refresh(application)

    return application


@app.delete("/applications/{application_id}", response_model=ApplicationDelete)
def delete_application(application_id :int, db:Session=Depends(get_db)):
    application = db.get(Application,application_id)
    if application is None:
        raise HTTPException(
            status_code=404,
            detail="application not found"
        )
    db.delete(application)
    db.commit()
    return {"message":"application deleted"}


@app.patch("/applications/{application_id}",response_model=ApplicationResponse)
def patch_application(application_id :int, data : ApplicationUpdate, db :Session=Depends(get_db)):
    application = db.get(Application,application_id)
    if application is None:
        raise HTTPException(
            status_code=404,
            detail="application not found"
        )
    if data.company is not None:
        application.company = data.company
    if data.position is not None:
        application.position = data.position
    if data.status is not None:
        application.status = data.status.value
    db.commit()
    db.refresh(application)
    return application



