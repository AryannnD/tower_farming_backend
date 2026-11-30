
from app.db.sql_server import get_sql_server_connection
from app.repositories.user_repository import UserRepository
from app.core.security import hash_password, verify_password


def test_user_repository_create():

    connection = get_sql_server_connection()
    test_email = "sql-user-repository-test@example.com"
    test_password = "TemporaryTestPassword@123"

    user_created = False

    try:
        repository = UserRepository(connection)

        # 1. Make sure this test email is not already registered
        if repository.email_exists(test_email):
            raise RuntimeError(
                f"Test email {test_email} already exists. "
                "Remove or change it before running this test."
            )

        # 2. Generate an Argon2 password hash
        hashed_password = hash_password(test_password)

        # 3. Create the temporary SQL user
        created_user = repository.create_user(
            full_name="SQL Repository Test",
            email=test_email,
            password_hash=hashed_password,
            phone=None,
        )

        user_created = True

        print("\nUser created successfully!")
        print("User ID:", created_user["UserID"])
        print("Email:", created_user["Email"])

        # 4. Retrieve the user from Azure SQL
        saved_user = repository.get_by_email(test_email)

        assert saved_user is not None
        assert saved_user["Email"] == test_email

        print("\nUser retrieved successfully!")

        # 5. Verify the stored password hash
        password_valid = verify_password(
            test_password,
            saved_user["PasswordHash"],
        )

        assert password_valid is True

        print("Argon2 password verification: Passed")

        # 6. Verify an incorrect password is rejected
        incorrect_password_valid = verify_password(
            "WrongPassword@123",
            saved_user["PasswordHash"],
        )

        assert incorrect_password_valid is False

        print("Incorrect password rejection: Passed")

        # 7. Test retrieving the user by ID
        user_by_id = repository.get_by_id(
            created_user["UserID"]
        )

        assert user_by_id is not None
        assert user_by_id["Email"] == test_email

        print("User ID lookup: Passed")

        print("\nAll User Creation Tests Passed!")

    finally:
        # Delete only the temporary record created by this test
        if user_created:
            cursor = connection.cursor()

            try:
                cursor.execute(
                    """
                    DELETE FROM dbo.Users
                    WHERE Email = ?
                    """,
                    (test_email,),
                )
                connection.commit()
                print("\nTemporary test user deleted successfully!")

            except Exception:
                connection.rollback()
                raise

            finally:
                cursor.close()

        connection.close()


if __name__ == "__main__":
    test_user_repository_create()
