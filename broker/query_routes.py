import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .database import get_db
from .models import User, Connector, Query
from .dependencies import get_current_user
from .schemas import QuerySubmitRequest, QuerySubmitResponse
from .dependencies import get_current_connector
from .schemas import QueryResultRequest
from .sql_validation import validate_read_only_sql


router = APIRouter(
    prefix="/queries",
    tags=["SQL Query Execution"]
)


@router.post("/submit", response_model=QuerySubmitResponse)
def submit_query(
    data: QuerySubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    # Verify connector belongs to the logged-in user
    connector = db.query(Connector).filter(
        Connector.connection_id == data.connection_id,
        Connector.user_id == current_user.id
    ).first()

    if not connector:
        raise HTTPException(
            status_code=404,
            detail="Connector not found in your account."
        )

    # Validate SQL query before submission
    is_valid, validation_message = validate_read_only_sql(
        data.query
    )

    if not is_valid:
        raise HTTPException(
            status_code=400,
            detail=validation_message
        )

    # Generate unique query ID
    query_id = str(uuid.uuid4())

    # Create pending query
    new_query = Query(
        query_id=query_id,
        user_id=current_user.id,
        connection_id=connector.connection_id,
        query=data.query.strip(),
        status="pending"
    )

    db.add(new_query)
    db.commit()

    return QuerySubmitResponse(
        message="Query submitted successfully.",
        query_id=query_id,
        status="pending"
    )

@router.get("/next")
def get_next_query(
    connector=Depends(get_current_connector),
    db: Session = Depends(get_db)
):

    # Find the oldest pending query for this connector
    pending_query = db.query(Query).filter(
        Query.connection_id == connector.connection_id,
        Query.user_id == connector.user_id,
        Query.status == "pending"
    ).order_by(
        Query.created_at.asc()
    ).first()

    if not pending_query:
        return {
            "status": "idle",
            "message": "No pending queries."
        }

    # Atomically claim the query so another connector worker
    # cannot claim the same pending query at the same time.
    updated = db.query(Query).filter(
        Query.id == pending_query.id,
        Query.status == "pending"
    ).update(
        {"status": "processing"},
        synchronize_session=False
    )

    if updated != 1:
        db.rollback()
        return {
            "status": "idle",
            "message": "Query is already being processed."
        }

    db.commit()

    return {
        "query_id": pending_query.query_id,
        "query": pending_query.query,
        "status": "processing"
    }

@router.post("/{query_id}/result")
def submit_query_result(
    query_id: str,
    data: QueryResultRequest,
    connector=Depends(get_current_connector),
    db: Session = Depends(get_db)
):

    # Validate execution status
    if data.status not in ["completed", "failed"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid query execution status."
        )

    # Find query belonging to this connector
    query_record = db.query(Query).filter(
        Query.query_id == query_id,
        Query.connection_id == connector.connection_id,
        Query.user_id == connector.user_id
    ).first()

    if not query_record:
        raise HTTPException(
            status_code=404,
            detail="Query not found."
        )

    # Only processing queries can receive results
    if query_record.status != "processing":
        raise HTTPException(
            status_code=409,
            detail="Query is not in processing state."
        )

    # Save execution result
    query_record.status = data.status

    query_record.result = {
        "data": data.result,
        "error": data.error
    }

    db.commit()

    return {
        "message": "Query result received successfully.",
        "query_id": query_id,
        "status": query_record.status
    }

@router.get("/{query_id}/status")
def get_query_status(
    query_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    query_record = db.query(Query).filter(
        Query.query_id == query_id,
        Query.user_id == current_user.id
    ).first()

    if not query_record:
        raise HTTPException(
            status_code=404,
            detail="Query not found."
        )

    return {
        "query_id": query_record.query_id,
        "status": query_record.status,
        "result": query_record.result
    }