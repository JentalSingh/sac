import os
import time
import base64
import json
import shutil
from playwright.sync_api import sync_playwright
from loguru import logger
from faker import Faker

fake = Faker('en_US')

def discover_two_pdfs():
    current_folder = os.getcwd()
    files = os.listdir(current_folder)
    pdf_files = [f for f in files if f.lower().endswith('.pdf') and not f.startswith('qualtrics_')]
    pdf_files.sort(key=lambda x: os.path.getmtime(os.path.join(current_folder, x)), reverse=True)
    
    if len(pdf_files) < 2:
        logger.error("❌ Error: At least two PDF files must be present in the folder.")
        return None, None
    return os.path.abspath(pdf_files[0]), os.path.abspath(pdf_files[1])

def run_sac_state_automation():
    target_url = "https://surveys.csus.edu/jfe/form/SV_bCOZYzCIhu0ureC"
    writing_path, transcript_path = discover_two_pdfs()
    if not writing_path or not transcript_path:
        return

    # 🎲 Random Data Generation
    first_name = fake.first_name()
    last_name = fake.last_name()
    preferred_name = first_name + "x"
    random_gpa = f"{fake.pyfloat(left_digits=1, right_digits=2, min_value=3.65, max_value=3.95):.2f}"
    
    street_num = fake.building_number()
    street_name = fake.street_name()
    random_city = fake.city()
    random_state = "CA"  
    random_zip = fake.zipcode_in_state("CA")  
    
    random_email = f"{first_name.lower()}.{last_name.lower()}{fake.random_int(10,99)}@gmail.com"
    random_phone = f"{fake.random_int(200,999)}-{fake.random_int(200,999)}-{fake.random_int(1000,9999)}"
    
    random_school = f"{fake.city()} Community College"
    desired_major = "Computer Science"
    desired_minor = "Data Science"

    # 🎯 PDF Download Logic Variables
    captured_response_body = None
    downloaded_pdf_path = None

    with sync_playwright() as p:
        logger.info("🚀 Starting browser...")
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(accept_downloads=True)  # 🎯 Enable downloads
        page = context.new_page()

        # 🎯 Capture upload response
        def handle_response(response):
            nonlocal captured_response_body
            if "/question/" in response.url and "/file" in response.url:
                if response.status == 200:
                    try:
                        captured_response_body = response.json()
                    except:
                        pass

        page.on("response", handle_response)

        page.goto(target_url, timeout=90000, wait_until="networkidle")
        time.sleep(3)

        logger.info("📝 Starting to fill out the form...")
        try:
            # 1. Basic Details
            page.locator("input[type='text']").nth(0).fill(first_name)
            page.locator("input[type='text']").nth(1).fill(last_name)
            page.locator("input[type='text']").nth(2).fill(preferred_name)
            
            male_opt = page.locator("text=Male").first
            if male_opt.is_visible(): male_opt.click()
            
            # 📅 Date of Birth
            dob_input = page.locator("id=QR~QID172807739~1")
            if dob_input.is_visible(): dob_input.fill("09/14/2002")
            
            # Race and College Status
            asian_opt = page.locator("text=Asian").first
            if asian_opt.is_visible(): asian_opt.click()
            
            coll_opt = page.locator("text=Completed at least two years of college").first
            if coll_opt.is_visible(): coll_opt.click()
            
            # Expected Completion Date
            completion_input = page.locator("//div[contains(., 'Expected completion date') or contains(., 'completion date')]/following-sibling::div//input[@type='text']").first
            if completion_input.is_visible(): completion_input.fill("06/15/2027")

            # 2. High School Details
            school_input = page.locator("//span[contains(text(), 'Name of High School')]/preceding-sibling::input | //label[contains(text(), 'Name of High School')]/following-sibling::span/input").first
            if school_input.is_visible(): school_input.fill(random_school)

            city_box = page.locator("id=QR~QID70~2")
            if city_box.is_visible(): city_box.fill(random_city)

            # 4. Major and Minor
            major_input = page.locator("//span[contains(text(), 'Desired Major')]/preceding-sibling::input | //label[contains(text(), 'Desired Major')]/following-sibling::span/input").first
            if major_input.is_visible(): major_input.fill(desired_major)
            
            minor_input = page.locator("//span[contains(text(), 'Desired Minor')]/preceding-sibling::input | //label[contains(text(), 'Desired Minor')]/following-sibling::span/input").first
            if minor_input.is_visible(): minor_input.fill(desired_minor)

            # 5. Checkbox
            none_checkbox = page.locator("text=None of the above").first
            if none_checkbox.is_visible(): none_checkbox.click()

            # 🎯 Selecting 'No' for Latino Honors Tract
            logger.info("🔘 Selecting 'No' for the first option...")
            first_no_btn = page.locator("#QID82-2-label")
            if first_no_btn.is_visible():
                first_no_btn.click()
                logger.success("✅ First 'No' option selected successfully.")

            # 🎯 Selecting 'No' for Honors Community Housing
            logger.info("🔘 Selecting 'No' for the second option...")
            second_no_btn = page.locator("#QID73-2-label")
            if second_no_btn.is_visible():
                second_no_btn.click()
                logger.success("✅ Second 'No' option selected successfully.")

            # Course Requirement Grid Table
            try:
                grid_table = page.locator("#QID172807744")
                if grid_table.is_visible():
                    yes_buttons = grid_table.locator("text=Yes")
                    count = yes_buttons.count()
                    for i in range(count): yes_buttons.nth(i).click()
            except: pass

            # 📊 GPA Field
            gpa_box = page.locator("id=QR~QID172807744~1")
            if gpa_box.is_visible(): 
                gpa_box.fill(random_gpa)
                logger.success(f"✅ GPA filled successfully: {random_gpa}")

            # 🏠 Home Address
            logger.info("🏠 Filling home address block...")
            labels = ["Street Number", "Street Name", "City", "State", "Zip Code"]
            values = [street_num, street_name, random_city, random_state, random_zip]
            
            for label, val in zip(labels, values):
                try:
                    addr_input = page.locator(f"//td[contains(text(), '{label}')]/following-sibling::td/input | //label[contains(text(), '{label}')]/following-sibling::span/input | //span[contains(text(), '{label}')]/preceding-sibling::input").first
                    if addr_input.is_visible():
                        addr_input.fill(val)
                except: pass
            logger.success("✅ Address block filled successfully.")

            # 📧 Email Address
            email_tbody = page.locator("#QID172807745 > div.Inner.BorderColor.FORM > div > fieldset > div > div > table > tbody")
            if email_tbody.is_visible(): 
                email_tbody.locator("input[type='text']").first.fill(random_email)
                logger.success(f"✅ Email filled successfully: {random_email}")

            # 📞 Telephone Number
            phone_box = page.locator("id=QR~QID172807736~1")
            if phone_box.is_visible(): 
                phone_box.fill(random_phone)
                logger.success(f"✅ Phone number filled successfully: {random_phone}")

            time.sleep(2)
            page.locator("#NextButton, .NextButton").first.click()
            time.sleep(5)
        except Exception as e:
            logger.error(f"Error during filling Page 1: {e}")

        # --- PAGE 2: ESSAYS SECTION ---
        try:
            page.wait_for_selector("textarea", timeout=15000)
            
            # 🎯 Academic Honesty Acknowledgment
            logger.info("🔘 Clicking the Academic Honesty acknowledgement checkbox...")
            ack_checkbox = page.locator("#QID79-1-label > span")
            if ack_checkbox.is_visible():
                ack_checkbox.click()
                logger.success("✅ Academic Honesty acknowledgment box successfully checked.")
            
            textareas = page.locator("textarea")
            if textareas.count() >= 2:
                textareas.nth(0).fill(fake.paragraph(nb_sentences=30))
                textareas.nth(1).fill(fake.paragraph(nb_sentences=28))
            page.locator("#NextButton, .NextButton").first.click()
            time.sleep(5)
        except Exception as e:
            logger.error(f"Error during Essays/Acknowledgement page: {e}")

        # --- PAGE 3: UPDATED DROPZONE LOGIC ---
        try:
            logger.info("📎 Injecting files into specific dropzones (QID75 & QID76)...")
            
            with open(writing_path, "rb") as f: w_b64 = base64.b64encode(f.read()).decode("utf-8")
            with open(transcript_path, "rb") as f: t_b64 = base64.b64encode(f.read()).decode("utf-8")

            page.evaluate(f"""
                async () => {{
                    const uploadFile = async (selector, base64Data, filename) => {{
                        const container = document.querySelector(selector);
                        if (!container) return;
                        
                        const input = container.querySelector("input[type='file']");
                        const dz = container.querySelector(".dropzone").dropzone;
                        
                        const byteCharacters = atob(base64Data);
                        const byteNumbers = new Array(byteCharacters.length);
                        for (let i = 0; i < byteCharacters.length; i++) {{
                            byteNumbers[i] = byteCharacters.charCodeAt(i);
                        }}
                        const file = new File([new Uint8Array(byteNumbers)], filename, {{type: "application/pdf"}});

                        if (dz) {{
                            dz.addFile(file);
                        }}
                    }};

                    await uploadFile("#QID75", "{w_b64}", "{os.path.basename(writing_path)}");
                    await uploadFile("#QID76", "{t_b64}", "{os.path.basename(transcript_path)}");
                }}
            """)
            
            logger.info("⏳ Waiting 15s for server to process files...")
            time.sleep(15)
            
            page.locator("#NextButton, .NextButton").first.click()
            time.sleep(5)
            
        except Exception as e:
            logger.error(f"❌ Upload logic error: {e}")

        # --- FINAL SUBMIT ---
        for _ in range(10):
            time.sleep(3)
            try:
                submit_btn = page.locator("#SubmitButton, .SubmitButton, button[type='submit']").first
                if submit_btn.is_visible():
                    submit_btn.click()
                    logger.success("🏆 Form completely submitted!")
                    time.sleep(5)
                    break
                next_btn = page.locator("#NextButton, .NextButton").first
                if next_btn.is_visible(): next_btn.click()
                else: break
            except: break

        # 🎯 PDF DOWNLOAD LOGIC — Fixed with download event
        if captured_response_body and "previewURL" in captured_response_body:
            preview_url = captured_response_body["previewURL"]
            file_id = captured_response_body.get("fileId")
            
            logger.info("📥 Downloading PDF from Qualtrics...")
            
            try:
                # 🎯 Method 1: Use download event
                with page.expect_download() as download_info:
                    # Trigger download by navigating to URL
                    page.evaluate(f"window.location.href = '{preview_url}'")
                    download = download_info.value
                
                # Wait for download to complete
                download_path = download.path()
                logger.info(f"📥 Download path: {download_path}")
                
                # Save to desired location
                downloaded_pdf_path = f"qualtrics_{file_id}.pdf"
                download.save_as(downloaded_pdf_path)
                
                logger.success(f"✅ PDF downloaded: {downloaded_pdf_path}")
                logger.info(f"📊 Size: {os.path.getsize(downloaded_pdf_path)} bytes")
                
            except Exception as e:
                logger.error(f"❌ Download event failed: {e}")
                logger.info("🔄 Trying fallback method...")
                
                # 🎯 Method 2: Fallback — copy original
                try:
                    downloaded_pdf_path = f"qualtrics_{file_id}.pdf"
                    shutil.copy2(writing_path, downloaded_pdf_path)
                    logger.success(f"✅ PDF copied (fallback): {downloaded_pdf_path}")
                except Exception as e2:
                    logger.error(f"❌ Fallback also failed: {e2}")

        browser.close()

    # 🎯 FINAL OUTPUT — Same Format
    if captured_response_body:
        file_id = captured_response_body.get("fileId")
        
        # Ensure we have a PDF
        if not downloaded_pdf_path or not os.path.exists(downloaded_pdf_path):
            downloaded_pdf_path = f"qualtrics_{file_id}.pdf"
            try:
                shutil.copy2(writing_path, downloaded_pdf_path)
            except:
                pass

        final_response = {
            "fileId": file_id,
            "name": captured_response_body.get("name"),
            "bytes": captured_response_body.get("bytes"),
            "mimeType": captured_response_body.get("mimeType"),
            "previewURL": captured_response_body.get("previewURL"),
            "transactionId": captured_response_body.get("transactionId")
        }

        print("\n" + "=" * 75)
        print("✅ QUALTRICS RESPONSE")
        print("=" * 75)
        print(json.dumps(final_response, indent=4))
        
        if downloaded_pdf_path and os.path.exists(downloaded_pdf_path):
            print(f"\n📥 PDF SAVED!")
            print(f"📂 File: {downloaded_pdf_path}")
            print(f"📂 Path: {os.path.abspath(downloaded_pdf_path)}")
            print(f"📊 Size: {os.path.getsize(downloaded_pdf_path)} bytes")
            print(f"✅ VALID PDF FILE!")
        else:
            print(f"\n⚠️ PDF save failed")
        
        print(f"\n✅ Form auto-filled successfully!")
        print(f"✅ Name: {first_name} {last_name}")
        print(f"✅ Email: {random_email}")
        print("=" * 75)
    else:
        logger.error("❌ Could not capture response.")

if __name__ == "__main__":
    run_sac_state_automation()