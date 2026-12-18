"""Mailable for WelcomeMail."""

from laravelpy_mail import Mailable


class WelcomeMail(Mailable):
    """WelcomeMail mailable."""

    def build(self) -> "Mailable":
        return self.subject("Subject").view("emails.welcomemail")
