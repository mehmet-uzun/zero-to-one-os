"""Example page object. Replace the AutomationIds with the ones the app exposes."""
from pages.base_page import BasePage


class LoginPage(BasePage):
    @property
    def username(self):
        return self.by_id("usernameInput")

    @property
    def password(self):
        return self.by_id("passwordInput")

    @property
    def btn_login(self):
        return self.by_id("btnLogin")

    @property
    def error_label(self):
        return self.by_id("lblError")

    def login(self, user, pwd):
        self.type_text(self.username, user)
        self.type_text(self.password, pwd)
        self.click(self.btn_login)

    def login_ok(self, user, pwd, main_title):
        self.login(user, pwd)
        return self.wait_window(main_title)

    def login_fail(self, user, pwd):
        self.login(user, pwd)
        self.wait_visible(self.error_label)
        return self.get_text(self.error_label)
