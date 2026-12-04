import hmac
import logging
import os
from pathlib import Path

import mysql.connector as mc
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import ObjectProperty, StringProperty
from kivymd.app import MDApp
from kivymd.uix.list import OneLineIconListItem
from kivymd.uix.menu import MDDropdownMenu
from kivymd.uix.pickers import MDDatePicker
from kivymd.uix.scrollview import MDScrollView

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    # python-dotenv is optional; environment variables can be set directly.
    pass

LOGGER = logging.getLogger(__name__)

SUPPLIER_ID_BY_INDEX = {
    "0": 1,  # 1:Stationary:Kumar
    "1": 2,  # 2:Grocery:Gowda
    "2": 3,  # 3:Clothes:Pandey
    "3": 4,  # 4:Fruits:Sharma
    "4": 5,  # 5:Vegetables:Thakur
    "5": 6,  # 6:Frozen_department:Gokul
    "6": 7,  # 7:Kid_section:Prashanth
    "7": 8,  # 8:Household:Sulaiman
}

PRODUCT_TYPE_BY_INDEX = {
    "0": "stationary",
    "1": "grocery",
    "2": "fruits",
    "3": "vegetables",
    "4": "frozen department",
    "5": "clothes",
    "6": "kid section",
    "7": "household",
}


def next_id_from_max(rows) -> int:
    """Safely compute next integer ID even when a table is empty."""
    if not rows or rows[0] is None or rows[0][0] is None:
        return 1
    return int(rows[0][0]) + 1


def calculate_line_total(unit_mrp: float, qty: int) -> float:
    """Compute line item price using MRP and positive quantity."""
    if qty <= 0:
        raise ValueError("Quantity must be a positive integer.")
    if unit_mrp < 0:
        raise ValueError("MRP cannot be negative.")
    return float(unit_mrp) * qty


def calculate_discounted_bill(items: list[float], discount_percent: float = 0.0) -> float:
    """Compute total bill after applying a clamped percentage discount."""
    subtotal = float(sum(items))
    clamped = max(0.0, min(100.0, float(discount_percent)))
    return round(subtotal * (1.0 - clamped / 100.0), 2)


def verify_admin_credentials(
    username: str,
    password: str,
    expected_user: str | None = None,
    expected_password: str | None = None,
) -> tuple[bool, str]:
    """Verify admin credentials using constant-time comparison."""
    exp_user = os.environ.get("ADMIN_USER", "admin") if expected_user is None else expected_user
    exp_pass = os.environ.get("ADMIN_PASSWORD") if expected_password is None else expected_password

    if not exp_pass:
        return (
            False,
            "ADMIN_PASSWORD is not configured. Copy .env.example to .env and set ADMIN_PASSWORD.",
        )

    user_ok = hmac.compare_digest(username or "", exp_user or "")
    pass_ok = hmac.compare_digest(password or "", exp_pass)
    if user_ok and pass_ok:
        return True, "Authenticated."
    return False, "Invalid username or password."


def parse_int_field(raw: str, field_name: str) -> int | None:
    """Parse an integer input string, returning None on invalid input."""
    text = (raw or "").strip()
    if not text:
        LOGGER.warning("Missing required numeric field: %s", field_name)
        return None
    try:
        return int(text)
    except ValueError:
        LOGGER.warning("Invalid integer for %s: %r", field_name, text)
        return None


def parse_float_field(raw: str, field_name: str) -> float | None:
    """Parse a numeric input string, returning None on invalid input."""
    text = (raw or "").strip()
    if not text:
        LOGGER.warning("Missing required numeric field: %s", field_name)
        return None
    try:
        return float(text)
    except ValueError:
        LOGGER.warning("Invalid number for %s: %r", field_name, text)
        return None


def create_db_connection():
    """Create a MySQL connection from environment variables (deferred until runtime)."""
    password = os.environ.get("DB_PASSWORD")
    if not password:
        raise RuntimeError(
            "DB_PASSWORD is not set. Copy .env.example to .env and fill in your credentials."
        )
    return mc.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        user=os.environ.get("DB_USER", "root"),
        password=password,
        database=os.environ.get("DB_NAME", "supermarket"),
    )


class ContentNavigationDrawer(MDScrollView):
    screen_manager = ObjectProperty()
    nav_drawer = ObjectProperty()


class IconListItem(OneLineIconListItem):
    icon = StringProperty()


class Example(MDApp):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        kv_path = Path(__file__).resolve().parent / "mainscreen.kv"
        self.screen = Builder.load_file(str(kv_path))
        self.prod = ""
        self.supp = 0
        self.value = None
        self.value_2 = None
        self.value_3 = None
        self.z: list[float] = []
        self.emp_id = 0
        self.conn = None
        self.cursor = None

        menu_prod = [
            {
                "viewclass": "IconListItem",
                "text": "Stationary",
                "height": dp(56),
                "icon": "pencil",
                "on_release": lambda y="0": self.menu_callback_prod(y),
            },
            {
                "height": dp(56),
                "text": "Grocery",
                "icon": "barley",
                "viewclass": "IconListItem",
                "on_release": lambda y="1": self.menu_callback_prod(y),
            },
            {
                "text": "Fruits",
                "icon": "fruit-cherries",
                "height": dp(56),
                "viewclass": "IconListItem",
                "on_release": lambda y="2": self.menu_callback_prod(y),
            },
            {
                "text": "Vegetables",
                "icon": "sprout",
                "height": dp(56),
                "viewclass": "IconListItem",
                "on_release": lambda y="3": self.menu_callback_prod(y),
            },
            {
                "text": "Frozen department",
                "icon": "snowflake",
                "height": dp(56),
                "viewclass": "IconListItem",
                "on_release": lambda y="4": self.menu_callback_prod(y),
            },
            {
                "text": "Clothes",
                "icon": "tshirt-crew",
                "height": dp(56),
                "viewclass": "IconListItem",
                "on_release": lambda y="5": self.menu_callback_prod(y),
            },
            {
                "text": "Kid Section",
                "icon": "cart-outline",
                "height": dp(56),
                "viewclass": "IconListItem",
                "on_release": lambda y="6": self.menu_callback_prod(y),
            },
            {
                "text": "Household",
                "icon": "home",
                "height": dp(56),
                "viewclass": "IconListItem",
                "on_release": lambda y="7": self.menu_callback_prod(y),
            },
        ]
        self.menuitems = MDDropdownMenu(
            caller=self.screen.ids.field,
            items=menu_prod,
            position="bottom",
            width_mult=4,
        )

        menu_supp = [
            {
                "viewclass": "IconListItem",
                "text": "1:Stationary:Kumar",
                "height": dp(56),
                "icon": "pencil",
                "on_release": lambda w="0": self.depart_call(w),
            },
            {
                "height": dp(56),
                "text": "2:Grocery:Gowda",
                "icon": "barley",
                "viewclass": "IconListItem",
                "on_release": lambda w="1": self.depart_call(w),
            },
            {
                "text": "3:Clothes:Pandey",
                "icon": "tshirt-crew",
                "height": dp(56),
                "viewclass": "IconListItem",
                "on_release": lambda w="2": self.depart_call(w),
            },
            {
                "text": "4:Fruits:Sharma",
                "icon": "fruit-cherries",
                "height": dp(56),
                "viewclass": "IconListItem",
                "on_release": lambda w="3": self.depart_call(w),
            },
            {
                "text": "5:Vegetables:Thakur",
                "icon": "sprout",
                "height": dp(56),
                "viewclass": "IconListItem",
                "on_release": lambda w="4": self.depart_call(w),
            },
            {
                "text": "6:Frozen_department:Gokul",
                "icon": "snowflake",
                "height": dp(56),
                "viewclass": "IconListItem",
                "on_release": lambda w="5": self.depart_call(w),
            },
            {
                "text": "7:Kid_section:Prashanth",
                "icon": "cart-outline",
                "height": dp(56),
                "viewclass": "IconListItem",
                "on_release": lambda w="6": self.depart_call(w),
            },
            {
                "text": "8:Household:Sulaiman",
                "icon": "home",
                "height": dp(56),
                "viewclass": "IconListItem",
                "on_release": lambda w="7": self.depart_call(w),
            },
        ]
        self.suppitems = MDDropdownMenu(
            caller=self.screen.ids.field_,
            items=menu_supp,
            position="bottom",
            width_mult=4,
        )

    def _get_cursor(self):
        """Lazily open a MySQL connection and return (conn, cursor), or (None, None) on failure."""
        if self.conn is not None and self.conn.is_connected():
            return self.conn, self.cursor
        try:
            self.conn = create_db_connection()
            self.cursor = self.conn.cursor()
            return self.conn, self.cursor
        except Exception as exc:
            LOGGER.error("Database connection failed: %s", exc)
            if self.root and "login_status" in self.root.ids:
                self.root.ids.login_status.text = f"Database error: {exc}"
            return None, None

    def on_stop(self):
        if self.cursor is not None:
            try:
                self.cursor.close()
            except Exception:
                pass
        if self.conn is not None:
            try:
                self.conn.close()
            except Exception:
                pass

    def depart_call(self, dept_text):
        self.supp = SUPPLIER_ID_BY_INDEX.get(str(dept_text), 0)
        self.suppitems.dismiss()

    def menu_callback_prod(self, text_item_prod):
        self.prod = PRODUCT_TYPE_BY_INDEX.get(str(text_item_prod), "")
        self.menuitems.dismiss()

    def on_save_2(self, instance, value_2, date_range):
        self.value_2 = value_2

    def on_cancel_2(self, instance, value):
        pass

    def show_date_picker_2(self):
        date_dialog = MDDatePicker()
        date_dialog.bind(on_save=self.on_save_2, on_cancel=self.on_cancel_2)
        date_dialog.open()

    def on_save(self, instance, value, date_range):
        self.value = value

    def on_cancel(self, instance, value):
        pass

    def show_date_picker(self):
        date_dialog = MDDatePicker()
        date_dialog.bind(on_save=self.on_save, on_cancel=self.on_cancel)
        date_dialog.open()

    def on_save_3(self, instance, value_3, date_range):
        self.value_3 = value_3

    def on_cancel_3(self, instance, value):
        pass

    def show_date_picker_3(self):
        date_dialog = MDDatePicker()
        date_dialog.bind(on_save=self.on_save_3, on_cancel=self.on_cancel_3)
        date_dialog.open()

    def custpress(self):
        conn, cur = self._get_cursor()
        if cur is None:
            return
        name = self.root.ids.name.text.strip()
        address = self.root.ids.address_c.text.strip()
        phone = parse_int_field(self.root.ids.number.text, "phone")
        if not name or not address or phone is None or self.value is None:
            LOGGER.warning("Please fill customer name, address, phone, and join date.")
            return

        cur.execute("SELECT MAX(cid) FROM customer")
        top = next_id_from_max(cur.fetchall())
        cur.execute(
            "INSERT INTO customer (cid, cname, cjoindate, money_spent, caddress, phone, employee_id) "
            "VALUES (%s, %s, %s, 0, %s, %s, %s)",
            (top, name, self.value, address, str(phone), self.emp_id),
        )
        conn.commit()

    def prodpress(self):
        conn, cur = self._get_cursor()
        if cur is None:
            return
        prodname = self.root.ids.prodid.text.strip()
        mrp = parse_float_field(self.root.ids.markp.text, "mrp")
        cp = parse_float_field(self.root.ids.costp.text, "cp")
        if not prodname or not self.prod or self.supp <= 0 or mrp is None or cp is None:
            LOGGER.warning("Please fill product name, type, supplier, MRP, and cost price.")
            return

        cur.execute("SELECT MAX(pid) FROM product")
        top = next_id_from_max(cur.fetchall())
        cur.execute(
            "INSERT INTO product (pid, pname, product_type, mrp, cp, supplier_id) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (top, prodname, self.prod, mrp, cp, self.supp),
        )
        conn.commit()

    def promopress(self):
        conn, cur = self._get_cursor()
        if cur is None:
            return
        disc = parse_int_field(self.root.ids.discount.text, "discount")
        dept_name = self.root.ids.departpromo.text.strip()
        if disc is None or not (0 <= disc <= 100) or not dept_name or self.value is None:
            LOGGER.warning("Please provide a valid discount (0-100), department, and validity date.")
            return

        cur.execute("SELECT did FROM department WHERE dept_name = %s", (dept_name,))
        did_rows = cur.fetchall()
        if not did_rows:
            LOGGER.warning("Department not found: %s", dept_name)
            return
        didp = did_rows[0][0]

        cur.execute("SELECT MAX(promo_id) FROM promo")
        top = next_id_from_max(cur.fetchall())
        cur.execute(
            "INSERT INTO promo (promo_id, discount, validity, dept) VALUES (%s, %s, %s, %s)",
            (top, disc, self.value, didp),
        )
        conn.commit()

    def updatepr(self):
        conn, cur = self._get_cursor()
        if cur is None:
            return
        promo_id = parse_int_field(self.root.ids.promoin.text, "promo_id")
        disprt = parse_int_field(self.root.ids.discountmf.text, "discount")
        if promo_id is None or disprt is None or not (0 <= disprt <= 100):
            LOGGER.warning("Invalid promo_id or discount value.")
            return

        cur.execute("UPDATE promo SET discount = %s WHERE promo_id = %s", (disprt, promo_id))
        if self.value is not None:
            cur.execute("UPDATE promo SET validity = %s WHERE promo_id = %s", (self.value, promo_id))
        conn.commit()

    def displaycust(self):
        conn, cur = self._get_cursor()
        if cur is None:
            return
        emp_id = parse_int_field(self.root.ids.empins.text, "employee_id")
        self.root.ids.discname.text = ""
        self.root.ids.discjoin.text = ""
        self.root.ids.dismoney.text = ""
        self.root.ids.discaddress.text = ""
        self.root.ids.discphone.text = ""
        if emp_id is None:
            self.root.ids.discname.text = "Invalid Employee ID"
            return

        cur.execute(
            "SELECT cname, cjoindate, money_spent, caddress, phone "
            "FROM customer WHERE employee_id = %s",
            (emp_id,),
        )
        discust = cur.fetchall()
        if not discust:
            self.root.ids.discname.text = "No customers found."
            return

        for cname, cjoindate, money_spent, caddress, phone in discust:
            self.root.ids.discname.text += f" {cname}\n"
            self.root.ids.discjoin.text += f" {cjoindate}\n"
            self.root.ids.dismoney.text += f" {money_spent}\n"
            self.root.ids.discaddress.text += f" {caddress}\n"
            self.root.ids.discphone.text += f" {phone}\n"

    def releasepb(self):
        conn, cur = self._get_cursor()
        if cur is None:
            return
        self.root.ids.discountp.text = ""
        self.root.ids.validityp.text = ""
        self.root.ids.deptp.text = ""

        dptc = self.root.ids.textu.text.strip()
        if not dptc:
            self.root.ids.discountp.text = "Enter a department name."
            return

        cur.execute(
            "SELECT discount, validity, promo_id FROM promo "
            "WHERE dept IN (SELECT did FROM department WHERE dept_name = %s)",
            (dptc,),
        )
        dispc = cur.fetchall()
        for discount, validity, promo_id in dispc:
            self.root.ids.discountp.text += f" {discount}\n"
            self.root.ids.validityp.text += f" {validity}\n"
            self.root.ids.deptp.text += f" {promo_id}\n"

    def employeepress(self):
        conn, cur = self._get_cursor()
        if cur is None:
            return
        emp_name = self.root.ids.empname.text.strip()
        address = self.root.ids.address.text.strip()
        salary = parse_float_field(self.root.ids.salary.text, "salary")
        if not emp_name or not self.prod or salary is None or self.value is None or self.value_2 is None:
            LOGGER.warning("Please fill employee name, department, salary, DOB, and join date.")
            return

        cur.execute("SELECT MAX(EMPLOYEE_ID) FROM employees")
        top = next_id_from_max(cur.fetchall())
        cur.execute(
            "INSERT INTO employees "
            "(EMPLOYEE_ID, employee_name, DEPARTMENT, ADDRESS, dob, EMPLOYEE_SALARY, join_date, EMPLOYEE_END_DATE) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            (top, emp_name, self.prod, address, self.value, salary, self.value_2, self.value_3),
        )
        conn.commit()

    def empdel(self):
        conn, cur = self._get_cursor()
        if cur is None:
            return
        emp_id = parse_int_field(self.root.ids.empid_d.text, "employee_id")
        if emp_id is None:
            return
        cur.execute("DELETE FROM employees WHERE EMPLOYEE_ID = %s", (emp_id,))
        conn.commit()

    def employeeundercust(self):
        conn, cur = self._get_cursor()
        if cur is None:
            return
        self.root.ids.outputofemp.text = ""
        cid = parse_int_field(self.root.ids.check.text, "cid")
        if cid is None:
            self.root.ids.outputofemp.text = "Invalid Customer ID"
            return

        cur.execute(
            "SELECT employee_name FROM employees "
            "WHERE EMPLOYEE_ID IN (SELECT employee_id FROM customer WHERE cid = %s)",
            (cid,),
        )
        for (cname,) in cur.fetchall():
            self.root.ids.outputofemp.text += f" {cname}\n"

    def delpromo(self):
        conn, cur = self._get_cursor()
        if cur is None:
            return
        promo_id = parse_int_field(self.root.ids.promo_id_delete.text, "promo_id")
        if promo_id is None:
            return
        cur.execute("DELETE FROM promo WHERE promo_id = %s", (promo_id,))
        conn.commit()

    def pressedempall(self):
        conn, cur = self._get_cursor()
        if cur is None:
            return
        self.root.ids.outputofemp.text = ""
        cur.execute("SELECT EMPLOYEE_ID, employee_name FROM employees")
        for _, cname in cur.fetchall():
            self.root.ids.outputofemp.text += f" {cname}\n"

    def addtransaction(self):
        conn, cur = self._get_cursor()
        if cur is None:
            self.root.ids.curprice.text = "Database unavailable"
            return

        pid = parse_int_field(self.root.ids.data.text, "pid")
        qty = parse_int_field(self.root.ids.quant.text, "qty")
        if pid is None or qty is None or qty <= 0:
            self.root.ids.curprice.text = "Enter valid Product ID & Quantity"
            return

        cur.execute("SELECT mrp FROM product WHERE pid = %s", (pid,))
        rows = cur.fetchall()
        if not rows:
            self.root.ids.curprice.text = f"Product ID {pid} not found"
            return

        line_total = calculate_line_total(rows[0][0], qty)
        self.root.ids.curprice.text = f"Price: Rs:{line_total:.2f}"
        self.z.append(line_total)
        self.root.ids.bill.text = f"Bill: Rs:{sum(self.z):.2f}"

    def addtobill(self):
        """Reset current transaction cart and bill UI."""
        self.z.clear()
        self.root.ids.curprice.text = "Price:         Rs:0"
        self.root.ids.bill.text = "Bill: Rs:0"
        self.root.ids.add.disabled = False

    def empupdate(self):
        conn, cur = self._get_cursor()
        if cur is None:
            return
        emp_id = parse_int_field(self.root.ids.emp_id.text, "employee_id")
        salary = parse_float_field(self.root.ids.salary_u.text, "salary")
        if emp_id is None or salary is None:
            return
        cur.execute("UPDATE employees SET DEPARTMENT = %s WHERE EMPLOYEE_ID = %s", (self.prod, emp_id))
        cur.execute(
            "UPDATE employees SET ADDRESS = %s WHERE EMPLOYEE_ID = %s",
            (self.root.ids.address_u.text.strip(), emp_id),
        )
        cur.execute("UPDATE employees SET EMPLOYEE_SALARY = %s WHERE EMPLOYEE_ID = %s", (salary, emp_id))
        if self.value_3 is not None:
            cur.execute(
                "UPDATE employees SET EMPLOYEE_END_DATE = %s WHERE EMPLOYEE_ID = %s",
                (self.value_3, emp_id),
            )
        conn.commit()

    def displaydeptproduct(self):
        conn, cur = self._get_cursor()
        if cur is None:
            return
        self.root.ids.prodidout.text = ""
        self.root.ids.prodnameout.text = ""
        dept_name = self.root.ids.productdeptdisplayed.text.strip()
        if not dept_name:
            self.root.ids.prodnameout.text = "Enter a department name."
            return

        cur.execute(
            "SELECT pid, pname FROM product WHERE product_type IN "
            "(SELECT dept_name FROM department WHERE dept_name = %s)",
            (dept_name,),
        )
        for pid, pname in cur.fetchall():
            self.root.ids.prodidout.text += f" {pid}\n"
            self.root.ids.prodnameout.text += f" {pname}\n"

    def displayedallproduct(self):
        conn, cur = self._get_cursor()
        if cur is None:
            return
        self.root.ids.prodidout.text = ""
        self.root.ids.prodnameout.text = ""
        cur.execute("SELECT pname, pid FROM product")
        for pname, pid in cur.fetchall():
            self.root.ids.prodidout.text += f" {pid}\n"
            self.root.ids.prodnameout.text += f" {pname}\n"

    def updateprod(self):
        conn, cur = self._get_cursor()
        if cur is None:
            return
        pid = parse_int_field(self.root.ids.produpdate.text, "pid")
        mrp = parse_float_field(self.root.ids.updatedmrp.text, "mrp")
        if pid is None or mrp is None:
            return
        cur.execute("UPDATE product SET mrp = %s WHERE pid = %s", (mrp, pid))
        conn.commit()

    def delprod(self):
        conn, cur = self._get_cursor()
        if cur is None:
            return
        pid = parse_int_field(self.root.ids.proddelid.text, "pid")
        if pid is None:
            return
        cur.execute("DELETE FROM product WHERE pid = %s", (pid,))
        conn.commit()

    def employeeidsel(self):
        emp_id = parse_int_field(self.root.ids.curemp.text, "employee_id")
        if emp_id is not None:
            self.emp_id = emp_id

    def fulltransaction(self):
        conn, cur = self._get_cursor()
        if cur is None:
            self.root.ids.bill.text = "Database unavailable"
            return

        if not self.z:
            self.root.ids.bill.text = "Bill: Rs:0 (no items)"
            return

        promo_text = self.root.ids.prm.text.strip()
        discount = 0.0
        if promo_text:
            promo_id = parse_int_field(promo_text, "promo_id")
            if promo_id is not None:
                cur.execute("SELECT discount FROM promo WHERE promo_id = %s", (promo_id,))
                rows = cur.fetchall()
                if rows:
                    discount = float(rows[0][0])
                else:
                    LOGGER.warning("Promo code %s not found; applying 0%% discount.", promo_text)
            else:
                LOGGER.warning("Invalid promo code %r; applying 0%% discount.", promo_text)

        final_total = calculate_discounted_bill(self.z, discount)
        self.root.ids.bill.text = f"Bill is: Rs:{final_total:.2f}"

        cust_id = parse_int_field(self.root.ids.custid.text, "customer_id")
        if cust_id is not None:
            cur.execute(
                "UPDATE customer "
                "SET money_spent = COALESCE(money_spent, 0) + %s, employee_id = %s "
                "WHERE cid = %s",
                (final_total, self.emp_id, cust_id),
            )
            conn.commit()

        self.z.clear()
        self.root.ids.add.disabled = False

    def checkedlog(self):
        ok, message = verify_admin_credentials(
            self.root.ids.username.text,
            self.root.ids.password.text,
        )
        self.root.ids.loggedin.disabled = not ok
        if "login_status" in self.root.ids:
            self.root.ids.login_status.text = message

    def build(self):
        self.theme_cls.theme_style = "Dark"
        self.theme_cls.primary_palette = "Blue"
        return self.screen


if __name__ == "__main__":
    Example().run()
