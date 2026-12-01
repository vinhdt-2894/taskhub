from app.constants import PASSWORD_MAX_BYTES, PASSWORD_MIN_LENGTH


PROJECT_NOT_FOUND = "Project not found"
WORKSPACE_WRITE_FORBIDDEN = "You do not have write access to this workspace"
USER_NOT_FOUND = "User not found"
INVALID_ACCESS_TOKEN = "Invalid or missing access token"
INVALID_LOGIN = "Incorrect username or password"
USERNAME_OR_EMAIL_EXISTS = "Username or email already exists"
INVALID_PASSWORD_LENGTH = (
    f"Password must have at least {PASSWORD_MIN_LENGTH} characters "
    f"and at most {PASSWORD_MAX_BYTES} UTF-8 bytes"
)
INVALID_PASSWORD_ENCODING = "Password must be valid UTF-8"
TASK_ASSIGNEE_NOT_FOUND = "Task assignee does not exist"
TASK_LABELS_OUTSIDE_PROJECT = "All labels must exist in this project"
TASK_DUE_DATE_IN_PAST = "Due date cannot be in the past"
