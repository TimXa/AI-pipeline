import httpx
import json
import time
import asyncio
from sqlalchemy.orm import Session
from app.models import Job, Render, GenerationAttempt
from app.config import settings

class PipelineService:
    def __init__(self, db: Session):
        self.db = db

    async def process_vision_analysis(self, job_id: str, image_url: str):
        """
        Интеграция с Vision AI для анализа рендеров.
        Извлекает технические теги и типы снимков.
        """
        print(f"👀 [Vision] Начинаю анализ для задачи {job_id}...")
        start_time = time.time()
        
        job = self.db.query(Job).filter(Job.id == job_id).first()
        if not job:
            print(f"⚠️ [Vision] Задачи {job_id} нет в базе.")
            return

        job.status = "PROCESSING"
        self.db.commit()

        try:
            # Реальный HTTP запрос к Perplexity
            # Если ключа нет, используем мок для демонстрации
            if not settings.PERPLEXITY_API_KEY:
                print("ℹ️ [Vision] PERPLEXITY_API_KEY не задан, использую мок-данные.")
                await asyncio.sleep(1) # Имитация задержки
                ai_response_data = {
                    "detected_scene": "SHOT_03",
                    "confidence": 0.95,
                    "generated_prompt": "Cinematic shot of a modern kitchen with marble countertops, golden hour lighting.",
                    "technical_tags": ["interior", "modern", "luxury", "marble"],
                    "motion_recommendation": "MOTION_A"
                }
                full_raw_response = ai_response_data
            else:
                async with httpx.AsyncClient() as client:
                    response = await client.post(
                        "https://api.perplexity.ai/chat/completions",
                        headers={
                            "Authorization": f"Bearer {settings.PERPLEXITY_API_KEY}",
                            "Content-Type": "application/json"
                        },
                        json={
                            "model": "sonar-vision-online",
                            "messages": [
                                {
                                    "role": "user",
                                    "content": [
                                        {"type": "image_url", "image_url": {"url": image_url}},
                                        {"type": "text", "text": "ROLE: Vision AI Shot Classifier. TASK: Analyze this image and respond ONLY with valid JSON. OUTPUT: { \"detected_scene\": \"SHOT_XX\", \"confidence\": 0.95, \"generated_prompt\": \"...\", \"technical_tags\": [...], \"motion_recommendation\": \"MOTION_X\" }"}
                                    ]
                                }
                            ]
                        },
                        timeout=30.0
                    )
                    response.raise_for_status()
                    full_raw_response = response.json()
                    # Извлекаем JSON из текстового ответа (Perplexity возвращает контент в choices[0].message.content)
                    content = full_raw_response['choices'][0]['message']['content']
                    # Очищаем от возможных markdown-тегов
                    clean_content = content.replace("```json", "").replace("```", "").strip()
                    ai_response_data = json.loads(clean_content)

            processing_time = int(time.time() - start_time)
            print(f"✅ [Vision] AI ответил: сцена {ai_response_data.get('detected_scene')}")

            # Сохраняем результат в таблицу renders
            render = Render(
                job_id=job.id,
                source_image_url=image_url,
                detected_shot_type=ai_response_data.get("detected_scene"),
                confidence=ai_response_data.get("confidence"),
                generated_prompt=ai_response_data.get("generated_prompt"),
                technical_tags=ai_response_data.get("technical_tags"),
                motion_recommendation=ai_response_data.get("motion_recommendation"),
                full_analysis=full_raw_response,
                processing_time_sec=processing_time
            )
            self.db.add(render)
            
            job.status = "CLASSIFIED"
            self.db.commit()

        except Exception as e:
            print(f"❌ [Vision] Ошибка анализа: {str(e)}")
            job.status = "FAILED"
            # В реальном проекте создаем запись в renders с ошибкой
            render_error = Render(
                job_id=job.id,
                source_image_url=image_url,
                error_message=str(e)
            )
            self.db.add(render_error)
            self.db.commit()

    async def handle_qc_feedback(self, job_id: str, render_id: str, verdict: str, reason: str, suggested_fix: str):
        """
        Логика обработки обратной связи от QC.
        При FAIL инициирует повторную попытку с корректировкой параметров.
        """
        print(f"🧐 [QC] Пришел результат для {render_id}: {verdict}")

        job = self.db.query(Job).filter(Job.id == job_id).first()
        if not job:
            return {"error": "Job not found"}

        if verdict == "PASS":
            print("🎉 [QC] Все супер, картинка принята.")
            job.status = "COMPLETED"
            self.db.commit()
            return {"status": "completed"}

        # Считаем попытки
        attempts_count = self.db.query(GenerationAttempt).filter(GenerationAttempt.render_id == render_id).count()
        current_attempt_num = attempts_count + 1

        if current_attempt_num <= settings.MAX_RETRIES:
            print(f"🔄 [QC] Попытка #{current_attempt_num} провалилась. Пробую исправить...")
            
            # Начальные параметры
            new_params = {"structure_scale": 0.60, "cfg_scale": 7.5, "steps": 50, "sampler": "DPM++"}
            
            # Логика самоисправления по ТЗ
            if suggested_fix == "increase_structure_strength":
                new_params["structure_scale"] += 0.10
                print(f"🔧 [Fix] Увеличил structure_scale до {new_params['structure_scale']}")
            elif suggested_fix == "reduce_artifacts":
                new_params["cfg_scale"] -= 0.5
                print(f"🔧 [Fix] Уменьшил cfg_scale до {new_params['cfg_scale']}")
            
            # Сохраняем попытку
            attempt = GenerationAttempt(
                render_id=render_id,
                attempt_number=current_attempt_num,
                qc_verdict="FAIL",
                failure_reason=reason,
                parameters=new_params
            )
            self.db.add(attempt)
            
            # Имитация вызова Nano Banana API
            print(f"🚀 [Gen] Отправил в Nano Banana API с параметрами: {new_params}")
            
            job.status = "PROCESSING"
            self.db.commit()
            return {"action": "retrying", "attempt": current_attempt_num, "params": new_params}
        
        else:
            print(f"🚨 [QC] Превышено число попыток ({settings.MAX_RETRIES}). Нужен ручной разбор.")
            job.status = "MANUAL_REVIEW"
            
            # Записываем финальную неудачную попытку
            final_attempt = GenerationAttempt(
                render_id=render_id,
                attempt_number=current_attempt_num,
                qc_verdict="FATAL_ERROR",
                failure_reason=f"Max retries reached. Last reason: {reason}"
            )
            self.db.add(final_attempt)
            self.db.commit()
            
            # Тут мог бы быть Slack алерт
            return {"action": "manual_review", "status": "FATAL_ERROR"}