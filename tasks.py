from robocorp.tasks import task
from robocorp import browser
from RPA.HTTP import HTTP
from RPA.Tables import Tables
from RPA.PDF import PDF
from RPA.Archive import Archive

ORDERS_URL = "https://robotsparebinindustries.com/orders.csv"
ROBOT_ORDER_URL = "https://robotsparebinindustries.com/#/robot-order"


@task
def order_robots_from_RobotSpareBin():
    """
    Orders robots from RobotSpareBin Industries Inc.
    Saves the order HTML receipt as a PDF file.
    Saves the screenshot of the ordered robot.
    Embeds the screenshot of the robot to the PDF receipt.
    Creates ZIP archive of the receipts and the images.
    """
    orders = get_orders()
    open_robot_order_website()
    for order in orders:
        close_annoying_modal()
        fill_the_form(order)
        preview_robot()
        submit_order(order)
    zip_receipts()


def get_orders():
    """Download the orders CSV and return it as a table."""
    http = HTTP()
    http.download(
        url=ORDERS_URL,
        target_file="./output/orders.csv",
        overwrite=True,
    )
    tables = Tables()
    return tables.read_table_from_csv("./output/orders.csv", header=True)


def open_robot_order_website():
    """Open the RobotSpareBin order page."""
    browser.configure(headless=False)
    browser.goto(ROBOT_ORDER_URL)


def close_annoying_modal():
    """Close the popup modal on the page."""
    page = browser.page()
    page.locator("button", has_text="Yep").click()


def fill_the_form(order):
    """Fill form fields for a single order row."""
    page = browser.page()
    page.locator("#head").select_option(order["Head"])
    page.locator(f"#id-body-{order['Body']}").click()
    page.get_by_placeholder("Enter the part number for the legs").fill(order["Legs"])
    page.locator("#address").fill(order["Address"])


def preview_robot():
    """Preview the robot before submitting."""
    page = browser.page()
    page.locator("#preview").click()


def submit_order(order, max_retries=3):
    """Submit the order, with retry logic for occasional failures."""
    page = browser.page()

    for _ in range(max_retries):
        page.locator("#order").click()

        # Check for success or error message
        if page.locator(".alert-success").is_visible():
            # Order succeeded: capture receipt and screenshot
            screenshot_path = screenshot_robot(order["Order number"])
            pdf_path = store_receipt_as_pdf(order["Order number"])
            embed_screenshot_to_receipt(screenshot_path, pdf_path)
            go_to_order_another_robot()
            return

        if page.locator(".alert-danger").is_visible():
            # Order failed: retry loop will continue
            continue

    raise RuntimeError("Failed to submit order after retries")


def store_receipt_as_pdf(order_number):
    """Store the order receipt as a PDF file."""
    page = browser.page()
    receipt_path = f"./output/receipts/{order_number}-receipt.pdf"
    receipt_html = page.locator("#receipt").inner_html()

    pdf = PDF()
    pdf.html_to_pdf(receipt_html, receipt_path)
    return receipt_path


def screenshot_robot(order_number):
    """Take a screenshot of the robot."""
    page = browser.page()
    screenshot_path = f"./output/created-robots/{order_number}-robot.png"
    page.locator("#robot-preview-image").screenshot(path=screenshot_path)
    return screenshot_path


def embed_screenshot_to_receipt(screenshot, pdf_file):
    """Embed the robot screenshot to the receipt PDF file."""
    pdf = PDF()
    pdf.add_files_to_pdf(files=[screenshot], target_document=pdf_file, append=True)


def go_to_order_another_robot():
    """Click the 'Order another robot' button to continue."""
    page = browser.page()
    page.locator("#order-another").click()


def zip_receipts():
    """Create a ZIP archive of all receipts."""
    archive = Archive()
    archive.archive_folder_with_zip(
        folder="./output/receipts",
        archive_name="./output/receipts/receipts.zip",
    )
