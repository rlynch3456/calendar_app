from dotenv import load_dotenv
import os
from email_package.error_codes import ErrorCode as Ec
from email_package.my_email import MyEmail
from email_package.validate import validate_email, validate_email_address
from email_package.error_codes import ErrorCode as Ec, ErrorCode

class EmailHelper:
    def __init__(self):

        load_dotenv()

        password = os.environ["SMTP_PASSWORD"]
        username = os.environ["SMTP_USERNAME"]
        smtp_server = os.environ["SMTP_SERVER"]
        port = int(os.environ["SMTP_PORT"])
        sender_email = os.environ["EMAIL_FROM"]

        self.email = MyEmail(username, password, sender_email, smtp_server, port)

    def validate_email(self, email_address):
        error, str = validate_email_address(email_address)
        print(f"{error=}", flush=True)
        if not error == Ec.SUCCESS:
            return False, str
        else:
            return True, "Ok"
    def create_and_send_email(self, subject: str, distro:dict[str, list[str]], content: str) -> Ec:
        ret = self.email.create_message(subject, distro, content)

        if ret != Ec.SUCCESS:
            print(f'Return Code: {ret}')
        else:
            ret, ret_string = self.email.send_message()

            print(f'Return Code: {ret}  {ret_string}')
