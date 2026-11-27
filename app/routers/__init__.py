from fastapi import APIRouter

from app.routers import auth, catalog, collections, my_applications, registry, review, students

router = APIRouter(prefix="/api")
router.include_router(auth.router)
router.include_router(students.router)
router.include_router(catalog.router)
router.include_router(collections.router)
router.include_router(my_applications.router)
router.include_router(review.router)
router.include_router(registry.router)
