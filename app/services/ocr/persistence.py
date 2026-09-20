"""OCR database persistence service."""

import logging
from typing import Any

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models.ocr import OCRBlock, PageOCR
from app.models.page import Page
from app.schemas.ocr import PageOCRResponse
from app.services.providers.ocr.base import OCRResult

logger = logging.getLogger(__name__)


async def persist_ocr_result(
    session: AsyncSession,
    page_id: int,
    provider_name: str,
    model_name: str,
    ocr_result: OCRResult,
) -> PageOCRResponse:
    """Persist normalized OCR output to the database.

    Args:
        session: Async database session
        page_id: The ID of the page the OCR result belongs to
        provider_name: The name of the OCR provider (e.g. 'paddleocr')
        model_name: The name of the model used
        ocr_result: The normalized OCR result from the provider

    Returns:
        PageOCRResponse representing the persisted data.

    Raises:
        ValueError: If the page does not exist.
    """
    # 1. Verify page exists
    result = await session.execute(select(Page).filter_by(id=page_id))
    page = result.scalar_one_or_none()
    if not page:
        raise ValueError(f"Page with id {page_id} does not exist.")

    # 2. Check for existing PageOCR
    stmt = select(PageOCR).filter_by(
        page_id=page_id,
        provider=provider_name,
        model=model_name,
    )
    result = await session.execute(stmt)
    page_ocr = result.scalar_one_or_none()

    if page_ocr:
        logger.info(f"Updating existing PageOCR for page {page_id} ({provider_name})")
        # Update existing record
        page_ocr.full_text = ocr_result.full_text
        page_ocr.status = "completed"
        # Delete existing blocks to replace them
        await session.execute(
            delete(OCRBlock).filter_by(page_ocr_id=page_ocr.id)
        )
    else:
        logger.info(f"Creating new PageOCR for page {page_id} ({provider_name})")
        # Create new record
        page_ocr = PageOCR(
            page_id=page_id,
            provider=provider_name,
            model=model_name,
            full_text=ocr_result.full_text,
            status="completed",
        )
        session.add(page_ocr)
        await session.flush()  # To get page_ocr.id

    # 3. Create new blocks
    for block_data in ocr_result.blocks:
        block = OCRBlock(
            page_ocr_id=page_ocr.id,
            text=block_data.text,
            x=block_data.x,
            y=block_data.y,
            width=block_data.width,
            height=block_data.height,
            confidence=block_data.confidence,
            sequence=block_data.sequence,
        )
        session.add(block)

    await session.commit()
    await session.refresh(page_ocr, ["blocks", "updated_at", "created_at"])

    return PageOCRResponse.model_validate(page_ocr)
