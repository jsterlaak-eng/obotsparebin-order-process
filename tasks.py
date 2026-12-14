
from robocorp.tasks import task
from robocorp import browser
from RPA.HTTP import HTTP
from RPA.PDF import PDF
from RPA.Archive import Archive
import csv
import os


@task
def order_robots_from_RobotSpareBin():
    """
    Orders robots from RobotSpareBin Industries Inc.
    Saves the order HTML receipt as a PDF file.
    Saves the screenshot of the ordered robot.
    Embeds the screenshot of the robot to the PDF receipt.
    Creates ZIP archive of the receipts and the images.
    """
    browser.configure(slowmo=10)
    os.makedirs("output/receipts", exist_ok=True)
    open_robot_order_website()
    orders = get_orders()
    read_orders_from_csv(orders)
    archive_receipts()


def open_robot_order_website():
    """Opens the RobotSpareBin Industries Inc. website."""
    browser.goto("https://robotsparebinindustries.com/#/robot-order")


def get_orders():
    """Downloads the orders CSV file and reads it as a table."""
    http = HTTP()
    http.download(url="https://robotsparebinindustries.com/orders.csv", overwrite=True)

    with open("orders.csv", "r") as file:
        orders = list(csv.DictReader(file))

    return orders


def close_annoying_modal():
    """Closes the annoying modal that pops up when opening the website."""
    page = browser.page()
    page.click("text=OK")


def read_orders_from_csv(orders):
    """Reads the orders from the CSV file and processes each order."""
    for row in orders:
        close_annoying_modal()
        fill_the_form(row)


def fill_the_form(order):
    """Fills in the order form and submits it."""
    page = browser.page()
    page.select_option("#head", str(order["Head"]))
    page.locator(f"input[name='body'][value='{order['Body']}']").check()
    page.locator("input[placeholder='Enter the part number for the legs']").fill(str(order["Legs"]))
    page.fill("#address", order["Address"])
    page.click("#preview")
    page.click("#order")

    while page.locator(".alert-danger").count():
        page.click("#order")

    page.locator("#receipt").wait_for(state="visible")

    pdf_file = store_receipt_as_pdf(order["Order number"])
    screenshot = screenshot_robot(order["Order number"])
    embed_screenshot_to_receipt(screenshot, pdf_file)

    page.click("#order-another")


def store_receipt_as_pdf(order_number):
    """Stores the order receipt as a PDF file."""
    page = browser.page()
    order_receipt_html = page.locator("#receipt").inner_html()
    pdf = PDF()
    pdf_file = f"output/receipts/{order_number}.pdf"
    pdf.html_to_pdf(order_receipt_html, pdf_file)
    return pdf_file


def screenshot_robot(order_number):
    """Takes a screenshot of the ordered robot."""
    page = browser.page()
    screenshot_file = f"output/receipts/{order_number}.png"
    page.locator("#robot-preview-image").screenshot(path=screenshot_file)
    return screenshot_file


def embed_screenshot_to_receipt(screenshot, pdf_file):
    """Embeds the screenshot of the ordered robot into the PDF receipt."""
    pdf = PDF()
    pdf.add_files_to_pdf(files=[screenshot], target_document=pdf_file, append=True)


def archive_receipts():
    """Archives all receipt PDFs into a single ZIP file."""
    archive = Archive()
    archive.archive_folder_with_zip("output/receipts", "output/receipts.zip", include="*.pdf")
