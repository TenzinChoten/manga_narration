"""Tests for OCR database persistence (Step 4.2B)."""

import dataclasses

import pytest
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.models.chapter import Chapter
from app.models.ocr import OCRBlock, PageOCR
from app.models.page import Page
from app.models.project import Project
from app.services.ocr.persistence import persist_ocr_result
from app.services.providers.ocr.base import OCRBlock as ProviderOCRBlock
from app.services.providers.ocr.base import OCRResult as ProviderOCRResult


@pytest.fixture
async def sample_page(db_session: AsyncSession) -> Page:
    """Create a sample project, chapter, and page."""
    project = Project(name="OCR Test Project")
    db_session.add(project)
    await db_session.flush()

    chapter = Chapter(project_id=project.id, chapter_number=1, title="Test Chapter")
    db_session.add(chapter)
    await db_session.flush()

    page = Page(chapter_id=chapter.id, page_number=1, image_path="test/path.png")
    db_session.add(page)
    await db_session.commit()
    await db_session.refresh(page)

    return page


@pytest.fixture
def sample_ocr_result() -> ProviderOCRResult:
    """Create a dummy OCRResult."""
    return ProviderOCRResult(
        full_text="Hello World",
        blocks=[
            ProviderOCRBlock(
                text="Hello",
                x=0.1,
                y=0.2,
                width=0.3,
                height=0.05,
                confidence=0.99,
                sequence=0,
            ),
            ProviderOCRBlock(
                text="World",
                x=0.1,
                y=0.3,
                width=0.4,
                height=0.05,
                confidence=0.95,
                sequence=1,
            ),
        ],
    )


@pytest.mark.asyncio
async def test_persist_ocr_result_creates_new(
    db_session: AsyncSession,
    sample_page: Page,
    sample_ocr_result: ProviderOCRResult,
) -> None:
    """Persist an OCRResult and verify the models."""
    response = await persist_ocr_result(
        session=db_session,
        page_id=sample_page.id,
        provider_name="test_provider",
        model_name="test_model",
        ocr_result=sample_ocr_result,
    )

    assert response.provider == "test_provider"
    assert response.model == "test_model"
    assert response.full_text == "Hello World"
    assert response.status == "completed"
    assert len(response.blocks) == 2

    # Verify DB state
    db_ocr = await db_session.execute(select(PageOCR).filter_by(page_id=sample_page.id))
    ocr = db_ocr.scalar_one()

    assert ocr.provider == "test_provider"
    assert ocr.model == "test_model"
    assert ocr.full_text == "Hello World"

    db_blocks = await db_session.execute(select(OCRBlock).filter_by(page_ocr_id=ocr.id).order_by(OCRBlock.sequence))
    blocks = db_blocks.scalars().all()
    
    assert len(blocks) == 2
    assert blocks[0].text == "Hello"
    assert blocks[0].x == 0.1
    assert blocks[0].confidence == 0.99
    assert blocks[0].sequence == 0


@pytest.mark.asyncio
async def test_persist_ocr_result_idempotency(
    db_session: AsyncSession,
    sample_page: Page,
    sample_ocr_result: ProviderOCRResult,
) -> None:
    """Persisting twice for the same page/provider/model replaces existing blocks."""
    # First persist
    await persist_ocr_result(
        session=db_session,
        page_id=sample_page.id,
        provider_name="test_provider",
        model_name="test_model",
        ocr_result=sample_ocr_result,
    )

    # Change the result slightly
    updated_result = dataclasses.replace(
        sample_ocr_result,
        full_text="Updated Text",
        blocks=sample_ocr_result.blocks[:1]
    )

    # Second persist
    await persist_ocr_result(
        session=db_session,
        page_id=sample_page.id,
        provider_name="test_provider",
        model_name="test_model",
        ocr_result=updated_result,
    )

    # Verify only 1 PageOCR exists
    db_ocr = await db_session.execute(select(PageOCR).filter_by(page_id=sample_page.id))
    ocrs = db_ocr.scalars().all()
    assert len(ocrs) == 1
    ocr = ocrs[0]

    assert ocr.full_text == "Updated Text"

    # Verify only 1 OCRBlock exists
    db_blocks = await db_session.execute(select(OCRBlock).filter_by(page_ocr_id=ocr.id))
    blocks = db_blocks.scalars().all()
    assert len(blocks) == 1


@pytest.mark.asyncio
async def test_persist_ocr_invalid_page(
    db_session: AsyncSession,
    sample_ocr_result: ProviderOCRResult,
) -> None:
    """Persisting with a non-existent page ID raises ValueError."""
    with pytest.raises(ValueError, match="does not exist"):
        await persist_ocr_result(
            session=db_session,
            page_id=99999,
            provider_name="test",
            model_name="test",
            ocr_result=sample_ocr_result,
        )


@pytest.mark.asyncio
async def test_invalid_coordinates_rejected_by_db(
    db_session: AsyncSession,
    sample_page: Page,
) -> None:
    """DB check constraint prevents coordinates outside [0.0, 1.0]."""
    ocr = PageOCR(
        page_id=sample_page.id,
        provider="test",
        model="test",
        full_text="text",
        status="completed",
    )
    db_session.add(ocr)
    await db_session.flush()

    invalid_block = OCRBlock(
        page_ocr_id=ocr.id,
        text="Out of bounds",
        x=-0.1,  # Invalid
        y=0.5,
        width=0.5,
        height=0.5,
        sequence=0,
    )
    db_session.add(invalid_block)
    
    with pytest.raises(IntegrityError, match="chk_ocr_blocks_x"):
        await db_session.commit()


@pytest.mark.asyncio
async def test_page_delete_cascades_to_ocr(
    db_session: AsyncSession,
    sample_page: Page,
    sample_ocr_result: ProviderOCRResult,
) -> None:
    """Deleting a page automatically deletes its PageOCR and OCRBlocks."""
    await persist_ocr_result(
        session=db_session,
        page_id=sample_page.id,
        provider_name="test",
        model_name="test",
        ocr_result=sample_ocr_result,
    )

    page_id = sample_page.id

    # Delete page
    await db_session.execute(delete(Page).filter_by(id=page_id))
    await db_session.commit()

    # Verify OCR data is gone
    ocrs = await db_session.execute(select(PageOCR).filter_by(page_id=page_id))
    assert not ocrs.scalars().all()

    blocks = await db_session.execute(select(OCRBlock))
    assert not blocks.scalars().all()
