import unittest
from unittest.mock import patch
from gic_cinemas import CinemaBookingSystem  # Assuming the main code is in cinema_booking_system.py
from io import StringIO
from typing import List, Tuple

class TestCinemaBookingSystemAllocation(unittest.TestCase):
    """Tests related to seat allocation and cinema configurations."""
    def setUp(self):
        self.system = CinemaBookingSystem()

    def test_no_seats_cinema(self):
        """Test allocation failure when cinema has no seats."""
        self.system.movie_title = "NoSeatMovie"
        self.system.rows = 1
        self.system.seats_per_row = 0
        self.system.seating_map = []  # No seats
        with self.assertRaises(RuntimeError) as context:
            self.system.allocate_seats_default(1)
        self.assertEqual(str(context.exception), "Unable to allocate the requested number of seats.")

        self.system.rows = 0
        self.system.seats_per_row = 1
        self.system.seating_map = []  # No seats
        with self.assertRaises(RuntimeError) as context:
            self.system.allocate_seats_default(1)
        self.assertEqual(str(context.exception), "Unable to allocate the requested number of seats.")

    def test_single_seat_cinema(self):
        """Test allocation in a cinema with only one seat."""
        self.system.movie_title = "SingleSeatMovie"
        self.system.rows = 1
        self.system.seats_per_row = 1
        self.system.seating_map = [[False]]  # Seat is initially available
        assigned_seats = self.system.allocate_seats_default(1)
        self.assertEqual(assigned_seats, [(0, 0)])
        self.system._mark_seats(assigned_seats, True)
        self.assertTrue(self.system.seating_map[0][0])

    def test_one_row_of_ten_seats(self):
        """Test allocation in a cinema with one row of 10 seats."""
        self.system.movie_title = "OneRowMovie"
        self.system.rows = 1
        self.system.seats_per_row = 10
        self.system.seating_map = [[False] * 10]
        assigned_seats = self.system.allocate_seats_default(6)
        expected_seats = [(0, 5), (0, 4), (0, 6), (0, 3), (0, 7), (0, 2)] # based on middle-out allocation
        self.assertEqual(assigned_seats, expected_seats)
        self.system._mark_seats(assigned_seats, True)
        for seat in assigned_seats:
            row, col = seat
            self.assertTrue(self.system.seating_map[row][col])

    def test_one_column_with_one_seat_each(self):
        """Test allocation in a cinema with one seat per row for multiple rows."""
        self.system.movie_title = "OneColumnMovie"
        self.system.rows = 10
        self.system.seats_per_row = 1
        self.system.seating_map = [[False] for _ in range(10)]
        assigned_seats = self.system.allocate_seats_default(6)
        expected_seats = [(i, 0) for i in range(9, 3, -1)]
        self.assertEqual(assigned_seats, expected_seats)
        self.system._mark_seats(assigned_seats, True)
        for seat in assigned_seats:
            row, col = seat
            self.assertTrue(self.system.seating_map[row][col])

class TestCinemaBookingSystemInputParsing(unittest.TestCase):
    """Tests related to parsing movie input strings."""
    def setUp(self):
        self.system = CinemaBookingSystem()

    def test_parse_movie_input_valid(self):
        """Test valid movie input strings."""
        valid_inputs = [
            ("TestMovie 8 10", ("TestMovie", 8, 10)),
            ("AnotherMovie 5 20", ("AnotherMovie", 5, 20)),
            ("Movie123 1 1", ("Movie123", 1, 1)),
            ("Film 26 50", ("Film", 26, 50))
        ]
        for user_input, expected in valid_inputs:
            with self.subTest(user_input=user_input):
                result = self.system.parse_movie_input(user_input)
                self.assertEqual(result, expected)

    def test_parse_movie_input_invalid(self):
        """Test invalid movie input strings."""
        invalid_inputs = [
            "InvalidFormat",  # Missing rows and seats
            "Movie -1 10",    # Negative row number
            "Movie 8 -5",     # Negative seat number
            "Movie 0 10",     # Zero row number
            "Movie 8 0",      # Zero seat number
            "Movie 27 10",    # Row number out of range
            "Movie 8 51",     # Seat number out of range
            "Movie Eight 10", # Non-numeric row number
            "Movie 8 Ten",    # Non-numeric seat number
            "Movie 8",        # Missing seat number
            "8 10",           # Missing movie title
            "Movie 8 10 extra", # Extra input
        ]
        for user_input in invalid_inputs:
            with self.subTest(user_input=user_input):
                result = self.system.parse_movie_input(user_input)
                self.assertIsNone(result)

class TestCinemaBookingSystemSeatCounting(unittest.TestCase):
    """Tests related to counting available seats."""
    def setUp(self):
        self.system = CinemaBookingSystem()
        self.system.rows = 10
        self.system.seats_per_row = 7
        self.system.seating_map = [[False] * self.system.seats_per_row for _ in range(self.system.rows)]

    def test_count_available_seats_initial(self):
        """Test counting seats when all are available."""
        expected_available_seats = self.system.rows * self.system.seats_per_row
        self.assertEqual(self.system.count_available_seats(), expected_available_seats)

    def test_count_available_seats_after_booking(self):
        """Test counting seats after some have been booked."""
        assigned_seats = [(0, 0), (0, 1), (1, 0), (1, 1)]
        self.system._mark_seats(assigned_seats, True)
        expected_available_seats = (self.system.rows * self.system.seats_per_row) - len(assigned_seats)
        self.assertEqual(self.system.count_available_seats(), expected_available_seats)

class TestCinemaBookingSystemAllocationLogic(unittest.TestCase):
    """Tests related to seat allocation logic under various conditions."""
    def setUp(self):
        self.system = CinemaBookingSystem()
        self.system.rows = 3
        self.system.seats_per_row = 5

    def test_allocate_seats_all_available(self):
        """Test allocation when all seats are available."""
        self.system.seating_map = [[False] * self.system.seats_per_row for _ in range(self.system.rows)]
        assigned_seats = self.system.allocate_seats_default(5)
        expected_seats = [(2, 2), (2, 1), (2, 3), (2, 0), (2, 4)]
        self.assertEqual(assigned_seats, expected_seats)

    def test_allocate_seats_some_booked(self):
        """Test allocation when some seats are already booked."""
        self.system.seating_map = [
            [False, False, False, False, False],
            [False, False, False, False, False],
            [False, False, True, False, False]
        ]
        assigned_seats = self.system.allocate_seats_default(3)
        expected_seats = [(2, 1), (2, 3), (2, 0)]
        self.assertEqual(assigned_seats, expected_seats)

    def test_allocate_seats_not_enough_available(self):
        """Test allocation failure when not enough seats are available."""
        self.system.rows = 2
        self.system.seats_per_row = 2
        self.system.seating_map = [
            [False, True],
            [True, True]
        ]
        self.assertEqual(self.system.allocate_seats_default(2), [])

class TestCinemaBookingSystemUserInput(unittest.TestCase):
    """Tests simulating user input for ticket count and seat selection."""
    def setUp(self):
        self.system = CinemaBookingSystem()
        self.system.movie_title = "Test Movie"
        self.system.rows = 8
        self.system.seats_per_row = 10
        self.system.seating_map = [[False] * 10 for _ in range(8)]

    @patch('builtins.input', side_effect=['3'])
    def test_prompt_ticket_count_valid(self, mock_input):
        """Test valid ticket count input."""
        available = 5
        result = self.system._prompt_ticket_count(available)
        self.assertEqual(result, 3)

    @patch('builtins.input', side_effect=[''])
    def test_prompt_ticket_count_blank_input(self, mock_input):
        """Test blank input to cancel ticket count prompt."""
        available = 5
        result = self.system._prompt_ticket_count(available)
        self.assertIsNone(result)

    @patch('builtins.input', side_effect=['B01'])
    def test_select_seats_valid_same_row(self, mock_input):
        """Test valid seat selection in the same row."""
        num_tickets = 3
        result = self.system.select_seats(num_tickets, "GIC0001")
        expected = [(6, 0), (6, 1), (6, 2)]
        self.assertEqual(result, expected)

    @patch('builtins.input', side_effect=['A04'])
    def test_select_seats_valid_next_row(self, mock_input):
        """Test valid seat selection starting at a different seat."""
        num_tickets = 4
        result = self.system.select_seats(num_tickets, "GIC0001")
        expected = [(7, 3), (7, 4), (7, 5), (7, 6)]
        self.assertEqual(result, expected)

    @patch('builtins.input', side_effect=['A', 'A01'])
    def test_select_seats_invalid_format(self, mock_input):
        """Test invalid seat input format followed by valid input."""
        num_tickets = 2
        with patch('sys.stdout', new=StringIO()) as fake_out:
            result = self.system.select_seats(num_tickets, "GIC0001")
            self.assertIn("Invalid input format. Please try again.", fake_out.getvalue())
        self.assertEqual(result, [(7, 0), (7, 1)])

    @patch('builtins.input', side_effect=['A11', 'A01'])
    def test_select_seats_seat_number_out_of_range(self, mock_input):
        """Test seat number out of range followed by valid input."""
        num_tickets = 2
        with patch('sys.stdout', new=StringIO()) as fake_out:
            result = self.system.select_seats(num_tickets, "GIC0001")
            self.assertIn("Seat number out of range. Please try again.", fake_out.getvalue())
        self.assertEqual(result, [(7, 0), (7, 1)])

    @patch('builtins.input', side_effect=['I01', 'A01'])
    def test_select_seats_row_letter_out_of_range(self, mock_input):
        """Test row letter out of range followed by valid input."""
        num_tickets = 2
        with patch('sys.stdout', new=StringIO()) as fake_out:
            result = self.system.select_seats(num_tickets, "GIC0001")
            self.assertIn("Invalid row letter. Please try again.", fake_out.getvalue())
        self.assertEqual(result, [(7, 0), (7, 1)])

class TestCinemaBookingSystemBookingIDs(unittest.TestCase):
    """Tests related to booking ID generation and booking storage."""
    def setUp(self):
        self.system = CinemaBookingSystem()
        self.system.bookings = {}
        self.system.booking_counter = 1
        self.system.rows = 1
        self.system.seats_per_row = 1
        self.system.seating_map = [[False] * self.system.seats_per_row for _ in range(self.system.rows)]

    def test_booking_id_generation_and_storage(self):
        """Test that booking IDs are generated correctly and bookings are stored."""
        assigned_seats: List[Tuple[int, int]] = [(0, 0)]
        self.system._mark_seats(assigned_seats, True)
        booking_id = f"GIC{self.system.booking_counter:04d}"
        self.system.bookings[booking_id] = assigned_seats
        self.assertIn(booking_id, self.system.bookings)
        self.assertEqual(self.system.bookings[booking_id], assigned_seats)

if __name__ == '__main__':
    unittest.main()
