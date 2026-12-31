from dotenv import load_dotenv
import os
from email_package.my_email import MyEmail
from email_package.validate import validate_email_address
from email_package.error_codes import ErrorCode as Ec
from flask_login import current_user
class EmailHelper:
    def __init__(self):

        load_dotenv()

        password = os.environ["SMTP_PASSWORD"]
        username = os.environ["SMTP_USERNAME"]
        smtp_server = os.environ["SMTP_SERVER"]
        port = int(os.environ["SMTP_PORT"])
        sender_email = os.environ["EMAIL_FROM"]
        self.email_suspend = os.environ["EMAIL_SUSPEND"]

        self.email = MyEmail(username, password, sender_email, smtp_server, port)

    def validate_email(self, email_address):
        if email_address == "":
            return True, "Ok"
        error, string = validate_email_address(email_address)
        if not error == Ec.SUCCESS:
            return False, string
        else:
            return True, "Ok"

    def send_email(self, event, subject: str, greeting: str, status: str):
        """
        Send an email about the event taking into account the status
        :param event:
        :return:
        """
        event_data = event.to_dict()
        print(event_data, flush=True)
        to_list = []
        to_list.append(repr(current_user.email).strip("'\""))
        to_list.append(repr(event_data.get('contact_email')).strip("'\""))
        html_body = f"""\
        <!DOCTYPE html>
        <html>
          <body style="font-family: Arial, sans-serif; color: #333333; line-height: 1.6;">

            <p>{greeting}</p>
            <p>
            Summary: {event_data.get('summary')}</br>
            Contact Name: {event_data.get('contact_name')}</br>
            Contact Email: {event_data.get('contact_email')}</br>
            Contact Phone: {event_data.get('contact_phone')}</br>
            Cost: {event_data.get('cost')}</br>
            Date: {event_data.get('date')}</br>
            Start Time: {event_data.get('dtstart').strftime("%I:%M %p").lstrip("0")}</br>
            End Time: {event_data.get('dtend').strftime("%I:%M %p").lstrip("0")}</br></br>
            Event Status: {status}
            </p>
          </body>
        </html>
        """
        self.create_and_send_email(subject, {"To": to_list}, html_body)

    def create_and_send_email(self, subject: str, distro:dict[str, list[str]], content: str) -> Ec:
        if self.email_suspend == "True":
            return True, "Email suspended"
        ret = self.email.create_message(subject, distro, content)

        if ret != Ec.SUCCESS:
            print(f'Return Code: {ret}')
        else:
            ret, ret_string = self.email.send_message()

            print(f'Return Code: {ret}  {ret_string}')
