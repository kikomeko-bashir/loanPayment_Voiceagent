"""
Loan Data Store Module

This module contains the loan data structures and dummy data
for testing the voice agent functionality.
"""

from dataclasses import dataclass
from decimal import Decimal
from datetime import date
from enum import Enum
from typing import Optional, List
import logging

logger = logging.getLogger(__name__)


class PaymentStatus(Enum):
    """Loan payment status values."""
    CURRENT = "current"
    OVERDUE = "overdue"
    PAID_OFF = "paid_off"


@dataclass
class LoanRecord:
    """Structure for loan information."""
    customer_name: str
    original_amount: Decimal
    current_balance: Decimal
    next_due_date: date
    payment_status: PaymentStatus


class LoanDataStore:
    """In-memory storage for dummy loan data."""
    
    def __init__(self):
        """Initialize with dummy loan records."""
        self.records = self._load_dummy_data()
        logger.info(f"Loaded {len(self.records)} loan records")
        
    def _load_dummy_data(self) -> List[LoanRecord]:
        """Load predefined dummy loan records."""
        return [
            LoanRecord(
                customer_name="John kikomeko",
                original_amount=Decimal("25000.00"),
                current_balance=Decimal("18500.00"),
                next_due_date=date(2024, 2, 15),
                payment_status=PaymentStatus.CURRENT
            ),
            LoanRecord(
                customer_name="Sarah Nagawa",
                original_amount=Decimal("50000.00"),
                current_balance=Decimal("42300.00"),
                next_due_date=date(2024, 1, 28),
                payment_status=PaymentStatus.OVERDUE
            ),
            LoanRecord(
                customer_name="Michael Opio",
                original_amount=Decimal("15000.00"),
                current_balance=Decimal("0.00"),
                next_due_date=date(2023, 12, 1),
                payment_status=PaymentStatus.PAID_OFF
            ),
            LoanRecord(
                customer_name="Emily Nakito",
                original_amount=Decimal("35000.00"),
                current_balance=Decimal("28750.00"),
                next_due_date=date(2024, 2, 10),
                payment_status=PaymentStatus.CURRENT
            ),
            LoanRecord(
                customer_name="David Magezi",
                original_amount=Decimal("60000.00"),
                current_balance=Decimal("55200.00"),
                next_due_date=date(2024, 2, 5),
                payment_status=PaymentStatus.CURRENT
            )
        ]
        
    def find_by_name(self, name: str) -> Optional[LoanRecord]:
        """Retrieve loan record by customer name (case-insensitive)."""
        name_lower = name.lower().strip()
        for record in self.records:
            if record.customer_name.lower() == name_lower:
                logger.info(f"Found loan record for: {record.customer_name}")
                return record
        logger.info(f"No loan record found for: {name}")
        return None
        
    def get_all_records(self) -> List[LoanRecord]:
        """Return all loan records for testing."""
        return self.records.copy()