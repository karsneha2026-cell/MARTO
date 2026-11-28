import sqlite3
from pathlib import Path

DATABASE_PATH = Path(__file__).resolve().parent.parent / "marto.db"

connection = sqlite3.connect(DATABASE_PATH)
cursor = connection.cursor()

emails = []

print("MARTO - Promote Three Trusted Admin Accounts")

for i in range(3):
    email = input(f"Enter registered email for admin {i + 1}: ").strip().lower()

    if not email or email in emails:
        print("Invalid or duplicate email. Please try again.")
        connection.close()
        exit()

    emails.append(email)

try:
    placeholders = ",".join(["?"] * 3)

    cursor.execute(
        f"SELECT email FROM users WHERE email IN ({placeholders})",
        emails
    )

    found_emails = [row[0].lower() for row in cursor.fetchall()]

    if len(found_emails) != 3:
        print("Error: All three email addresses must belong to registered users.")
        connection.rollback()
    else:
        cursor.execute(
            f"UPDATE users SET role = 'admin' WHERE email IN ({placeholders})",
            emails
        )

        connection.commit()
        print("Success! All three accounts are now admins.")

except sqlite3.Error as error:
    connection.rollback()
    print("Database error:", error)

finally:
    connection.close()