from fastapi import FastAPI, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from app.database import get_db, engine, Base
from app.models import WebhookRender, WebhookQC, Job
from app.services import PipelineService

# Создаем таблицы при старте (для удобства ревьювера)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Zero-Touch AI Pipeline")

@app.get("/")
async def root():
    return {"message": "AI Pipeline is running", "docs": "/docs"}

@app.post("/webhook/new-render")
async def receive_render(payload: WebhookRender, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """
    Принимаем рендер, создаем задачу и асинхронно запускаем Vision AI анализ.
    Реализована идемпотентность по property_id.
    """
    # Проверка на дубликаты (идемпотентность)
    existing_job = db.query(Job).filter(Job.property_id == payload.property_id, Job.status != "FAILED").first()
    if existing_job:
        print(f"♻️ [Webhook] Повторный запрос для {payload.property_id}. Пропускаю создание.")
        return {"status": "already_exists", "job_id": str(existing_job.id)}

    print(f"📥 [Webhook] Получен новый рендер: {payload.property_id}")
    
    # 1. Создаем запись в БД
    new_job = Job(property_id=payload.property_id, status="QUEUED")
    db.add(new_job)
    db.commit()
    db.refresh(new_job)
    
    # 2. В фоне запускаем анализ
    service = PipelineService(db)
    background_tasks.add_task(service.process_vision_analysis, str(new_job.id), payload.image_url)
    
    return {"status": "accepted", "job_id": str(new_job.id)}

@app.post("/webhook/qc-result")
async def receive_qc_result(payload: WebhookQC, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """
    Обработка результатов QA. Запускает логику самовосстановления (ретраи).
    """
    service = PipelineService(db)
    
    # Запускаем логику обработки (можно синхронно, если надо вернуть ответ сразу, 
    # или в фон, если API генерации долгий). Для теста сделаем await здесь.
    result = await service.handle_qc_feedback(
        job_id=payload.job_id,
        render_id=payload.render_id,
        verdict=payload.qc_result.verdict,
        reason=payload.qc_result.reason,
        suggested_fix=payload.qc_result.suggested_fix
    )
    
    return result