from fastapi import APIRouter

from app.api.v1.endpoints import (
    activity,
    auth,
    chat,
    conversations,
    documents,
    enrollments,
    health,
    learning_progress,
    llm_usage,
    practice,
    practice_history,
    practice_recommendations,
    preferences,
    rag_quality,
    signals,
    student_practice,
    subjects,
    topics,
    users,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(subjects.router)
api_router.include_router(activity.router)
api_router.include_router(enrollments.router)
api_router.include_router(documents.router)
api_router.include_router(topics.router)
api_router.include_router(signals.router)
api_router.include_router(preferences.router)
api_router.include_router(practice.router)
api_router.include_router(student_practice.router)
api_router.include_router(practice_history.router)
api_router.include_router(learning_progress.router)
api_router.include_router(practice_recommendations.router)
api_router.include_router(chat.router)
api_router.include_router(conversations.router)
api_router.include_router(llm_usage.router)
api_router.include_router(rag_quality.router)
