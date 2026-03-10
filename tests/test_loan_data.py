"""
Unit tests for loan data functionality.
"""

import unittest
from decimal import Decimal
from datetime import date

from data.loan_data import LoanDataStore, LoanRecord, PaymentStatus


class TestLoanDataStore(unittest.TestCase):
    """Test cases for LoanDataStore functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.data_store = LoanDataStore()
    
    def test_initialization_loads_dummy_data(self):
        """Test that initialization loads at least 5 loan records."""
        # Validates: Requirements 4.1, 10.2
        records = self.data_store.get_all_records()
        self.assertGreaterEqual(len(records), 5)
    
    def test_loan_record_structure_completeness(self):
        """Test that all loan records have required fields."""
        # Validates: Requirements 4.2
        records = self.data_store.get_all_records()
        for record in records:
            self.assertIsInstance(record.customer_name, str)
            self.assertIsInstance(record.original_amount, Decimal)
            self.assertIsInstance(record.current_balance, Decimal)
            self.assertIsInstance(record.next_due_date, date)
            self.assertIsInstance(record.payment_status, PaymentStatus)
    
    def test_balance_invariant(self):
        """Test that current balance is always <= original amount."""
        # Validates: Requirements 4.4
        records = self.data_store.get_all_records()
        for record in records:
            self.assertLessEqual(record.current_balance, record.original_amount)
    
    def test_payment_status_validity(self):
        """Test that payment status is always a valid enum value."""
        # Validates: Requirements 4.5
        records = self.data_store.get_all_records()
        valid_statuses = {PaymentStatus.CURRENT, PaymentStatus.OVERDUE, PaymentStatus.PAID_OFF}
        for record in records:
            self.assertIn(record.payment_status, valid_statuses)
    
    def test_find_by_name_case_insensitive(self):
        """Test that name lookup is case-insensitive."""
        # Test with known record
        record = self.data_store.find_by_name("john kikomeko")
        self.assertIsNotNone(record)
        self.assertEqual(record.customer_name, "John kikomeko")
        
        # Test with different case
        record = self.data_store.find_by_name("JOHN KIKOMEKO")
        self.assertIsNotNone(record)
        self.assertEqual(record.customer_name, "John kikomeko")
    
    def test_find_by_name_not_found(self):
        """Test that unknown names return None."""
        record = self.data_store.find_by_name("Unknown Customer")
        self.assertIsNone(record)


if __name__ == '__main__':
    unittest.main()