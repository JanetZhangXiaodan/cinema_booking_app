from typing import List, Tuple, Dict, Optional
import re

class CinemaBookingSystem:
    """
    A command-line cinema booking system for a single movie and seating map.
    Allows users to book tickets, select seats, and check bookings.
    """
    def __init__(self) -> None:
        """
        Initialize the CinemaBookingSystem with default values.
        """
        self.movie_title: Optional[str] = None
        self.rows: int = 0
        self.seats_per_row: int = 0
        self.seating_map: List[List[bool]] = []
        self.bookings: Dict[str, List[Tuple[int, int]]] = {}
        self.booking_counter: int = 1

    def parse_movie_input(self, user_input: str) -> Optional[Tuple[str, int, int]]:
        """
        Parse and validate the movie input string.
        Args:
            user_input (str): Input string in the format '[Title] [Row] [SeatsPerRow]'.
        Returns:
            Optional[Tuple[str, int, int]]: Tuple of (title, rows, seats_per_row) if valid, else None.
        """
        try:
            pattern = r"^(\S+)\s+(\d+)\s+(\d+)$"
            match = re.match(pattern, user_input.strip())
            if not match:
                return None
            title, rows_str, seats_str = match.groups()
            rows = int(rows_str)
            seats_per_row = int(seats_str)
            if not (1 <= rows <= 26):
                raise ValueError("Invalid number of rows. Please enter a value between 1 and 26.")
            if not (1 <= seats_per_row <= 50):
                raise ValueError("Invalid number of seats per row. Please enter a value between 1 and 50.")
            return title, rows, seats_per_row
        except ValueError as e:
            print(e)
            return None

    def get_movie_title_and_seating_map(self) -> None:
        """
        Prompt the user to define the movie title and seating map.
        Initializes the seating map upon valid input.
        """
        while True:
            try:
                user_input = input("Please define movie title and seating map in [Title] [Row] [SeatsPerRow] format:\n> ")
                parsed = self.parse_movie_input(user_input)
                if parsed is None:
                    raise ValueError("Invalid input format or values. Please try again.")
                title, rows, seats_per_row = parsed
                self.movie_title = title
                self.rows = rows
                self.seats_per_row = seats_per_row
                self.seating_map = [[False for _ in range(seats_per_row)] for _ in range(rows)]
                break
            except ValueError as e:
                print(e)

    def display_main_menu(self) -> None:
        """
        Display the main menu with options to book tickets, check bookings, or exit.
        """
        available_seats: int = self.count_available_seats()
        print(f"\nWelcome to GIC Cinemas")
        print(f"[1] Book tickets for {self.movie_title} ({available_seats} seats available)")
        print("[2] Check bookings")
        print("[3] Exit")
        print("Please enter your selection:")

    def count_available_seats(self) -> int:
        """
        Count the total number of available seats.
        Returns:
            int: Number of available seats.
        """
        return sum(row.count(False) for row in self.seating_map)

    def book_tickets(self) -> None:
        """
        Handle the ticket booking process, including seat allocation and confirmation.
        """
        try:
            available: int = self.count_available_seats()
            if available == 0:
                raise RuntimeError("Sorry, no seats available for booking.")
            num_tickets: Optional[int] = self._prompt_ticket_count(available)
            if num_tickets is None:
                return
            # 1. Assign seats automatically
            assigned_seats: List[Tuple[int, int]] = self.allocate_seats_default(num_tickets)
            if len(assigned_seats) < num_tickets:
                raise RuntimeError("Unable to allocate the requested number of seats. Please try again.")
            self._mark_seats(assigned_seats, True)

            booking_id: str = f"GIC{self.booking_counter:04d}"
            self.booking_counter += 1
            self.bookings[booking_id] = assigned_seats
            print(f"\nSuccessfully reserved {num_tickets} {self.movie_title} tickets.")
            print(f"Booking ID: {booking_id}")
            print("Selected seats:")
            self.display_seats(assigned_seats)

            # 2. Ask if user wants to keep the assigned seats
            while True:
                new_assigned_seats: Optional[List[Tuple[int, int]]] = self.select_seats(num_tickets, booking_id)
                if new_assigned_seats is None:
                    print(f"Booking id: {booking_id} confirmed")
                    break
                # 3. Confirm booking
                else:
                    self._mark_seats(self.bookings[booking_id], False)
                    self._mark_seats(new_assigned_seats, True)
                    self.bookings[booking_id] = new_assigned_seats
                    print(f"\nBooking id: {booking_id}")
                    print("Selected seats:")
                    self.display_seats(new_assigned_seats)
        except RuntimeError as e:
            print(e)

    def select_seats(self, num_tickets: int, booking_id: str) -> Optional[List[Tuple[int, int]]]:
        """
        Allow the user to select the starting seat, and automatically select the next seats to the right.
        Args:
            num_tickets (int): Number of tickets to allocate.
            booking_id (str): The booking ID for which seats are being selected.
        Returns:
            Optional[List[Tuple[int, int]]]: List of (row, col) tuples if successful, or None if cancelled.
        """
        while True:
            try:
                print("\nEnter blank to accept seat selection, or enter new seat position: ")
                seat_input: str = input("> ").strip()
                if seat_input == "":
                    return None
                if len(seat_input) < 2:
                    raise ValueError("Invalid input format. Please try again.")

                row_char = seat_input[0].upper()
                if not ('A' <= row_char <= chr(ord('A') + self.rows - 1)):
                    raise ValueError("Invalid row letter. Please try again.")

                start_col = int(seat_input[1:]) - 1
                row_idx = self.rows - 1 - (ord(row_char) - ord('A'))  # Map 'A' to the last row
                if not (0 <= start_col < self.seats_per_row):
                    raise ValueError("Seat number out of range. Please try again.")

                # Unmark temporarily booked seats for this booking
                for r, c in self.bookings.get(booking_id, []):
                    self.seating_map[r][c] = False
                selected_seats = []
                remaining_seats = num_tickets
                # Allocate seats from the specified position
                for col in range(start_col, self.seats_per_row):
                    if not self.seating_map[row_idx][col]:
                        selected_seats.append((row_idx, col))
                        remaining_seats -= 1
                        if remaining_seats == 0:
                            self._mark_seats(selected_seats, True)
                            return selected_seats
                # Use middle-out approach for remaining seats
                middle_col = self.seats_per_row // 2
                col_order = [middle_col]
                for offset in range(1, self.seats_per_row):
                    if middle_col - offset >= 0:
                        col_order.append(middle_col - offset)
                    if middle_col + offset < self.seats_per_row:
                        col_order.append(middle_col + offset)
                for next_row in range(row_idx - 1, -1, -1):
                    for col in col_order:
                        if not self.seating_map[next_row][col]:
                            selected_seats.append((next_row, col))
                            remaining_seats -= 1
                            if remaining_seats == 0:
                                self._mark_seats(selected_seats, True)
                                return selected_seats
                if remaining_seats > 0:
                    raise RuntimeError("Unable to allocate the requested number of seats. Please try again.")
            except (ValueError, RuntimeError) as e:
                print(e)
                self._mark_seats(self.bookings.get(booking_id, []), True)

    def _prompt_ticket_count(self, available: int) -> Optional[int]:
        """
        Prompts the user for the number of tickets to book.
        Args:
            available (int): Number of available seats.
        Returns:
            Optional[int]: Number of tickets to book, or None if the user cancels.
        """
        while True:
            user_input: str = input(f"\nEnter the number of tickets to book (available: {available}), or enter blank to go back to main menu:\n> ").strip()
            if user_input == "":
                return None
            try:
                num_tickets: int = int(user_input)
                if num_tickets <= 0:
                    raise ValueError("Please enter a positive number.")
                elif num_tickets > available:
                    raise ValueError(f"Sorry, there are only {available} seats available.")
                else:
                    return num_tickets
            except ValueError as e:
                print(e)

    def allocate_seats_default(self, num_tickets: int) -> List[Tuple[int, int]]:
        """
        Automatically allocate seats starting from the middle of the last row, moving outwards.
        Args:
            num_tickets (int): Number of tickets to allocate.
        Returns:
            List[Tuple[int, int]]: List of allocated seat coordinates.
        Raises:
            RuntimeError: If unable to allocate the requested number of seats.
        """
        if self.rows == 0 or self.seats_per_row == 0:
            raise RuntimeError("Unable to allocate the requested number of seats.")
        try:
            allocated_seats: List[Tuple[int, int]] = []
            tickets_left: int = num_tickets

            for row in range(self.rows - 1, -1, -1):
                # Calculate the middle column
                middle_col = self.seats_per_row // 2

                # Generate column order starting from the middle, then outwards
                col_order = [middle_col]
                for offset in range(1, self.seats_per_row):
                    if middle_col - offset >= 0:
                        col_order.append(middle_col - offset)
                    if middle_col + offset < self.seats_per_row:
                        col_order.append(middle_col + offset)

                for col in col_order:
                    if not self.seating_map[row][col] and tickets_left > 0:
                        allocated_seats.append((row, col))
                        tickets_left -= 1
                        if tickets_left == 0:
                            return allocated_seats

            if tickets_left > 0:
                raise RuntimeError("Unable to allocate the requested number of seats.")
            return allocated_seats
        except RuntimeError as e:
            print(e)
            return []

    def _mark_seats(self, seats: List[Tuple[int, int]], booked: bool) -> None:
        """
        Mark the given seats as booked or available in the seating map.
        Args:
            seats (List[Tuple[int, int]]): List of seat coordinates to mark.
            booked (bool): True to mark as booked, False to mark as available.
        """
        for r, c in seats:
            self.seating_map[r][c] = booked

    def display_seats(self, highlight_seats: Optional[List[Tuple[int, int]]] = None) -> None:
        """
        Display the seating layout in the console.
        Args:
            highlight_seats (Optional[List[Tuple[int, int]]]): Seats to highlight (e.g., currently selected).
        """
        if highlight_seats is None:
            highlight_seats = []
        highlight_set = set(highlight_seats)
        print("\n  SCREEN")
        print(" " + "-" * (self.seats_per_row * 2 - 1))
        row_labels = [chr(ord('A') + i) for i in range(self.rows - 1, -1, -1)]
        for display_row, row_label in enumerate(row_labels):
            row_idx = display_row
            print(row_label, end=' ')
            for col in range(self.seats_per_row):
                if (row_idx, col) in highlight_set:
                    print('o', end=' ')
                elif self.seating_map[row_idx][col]:
                    print('#', end=' ')
                else:
                    print('.', end=' ')
            print()
        print("  " + " ".join(str(i + 1) for i in range(self.seats_per_row)))

    def check_bookings(self) -> None:
        """
        Allow the user to enter a booking ID to view the seats booked under that ID.
        """
        try:
            if not self.bookings:
                raise LookupError("No bookings found.")
            while True:
                print("\nEnter booking id, or enter blank to go back to main menu: ")
                booking_id: str = input("> ").strip()
                if booking_id == "":
                        return
                if booking_id not in self.bookings:
                    raise KeyError("Booking ID not found. Please try again.")
                seats: List[Tuple[int, int]] = self.bookings[booking_id]
                print(f"\nBooking id: {booking_id}")
                print("Selected seats:")
                self.display_seats(seats)
        except (LookupError, KeyError) as e:
            print(e)

    def run(self) -> None:
        """
        Main loop of the system. Handles user interaction and menu navigation.
        """
        self.get_movie_title_and_seating_map()
        while True:
            self.display_main_menu()
            choice: str = input("> ").strip()
            if choice == '1':
                self.book_tickets()
            elif choice == '2':
                self.check_bookings()
            elif choice == '3':
                print("\nThank you for using GIC Cinemas system. Bye!")
                break
            else:
                print("Invalid choice. Please enter 1, 2, or 3.")

if __name__ == "__main__":
    system = CinemaBookingSystem()
    system.run()
