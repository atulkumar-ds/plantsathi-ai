"""Final Submission ZIP Builder and Verification Script.

Creates submission/final/Atul_Kumar_124ad0020_Industry4.0_Submission.zip:
- Packages 01_Project_Report, 02_Presentation, and 03_Program_Files under root folder:
  Atul_Kumar_124ad0020_Industry4.0_Submission/
- Verifies archive integrity by extracting to a temp directory and validating all files.
- Generates file manifest and size report.
"""

import os
import zipfile
import shutil
from pathlib import Path

SUBMISSION_DIR = Path("submission")
FINAL_DIR = SUBMISSION_DIR / "final"
FINAL_DIR.mkdir(parents=True, exist_ok=True)

ZIP_NAME = "Atul_Kumar_124ad0020_Industry4.0_Submission.zip"
ZIP_PATH = FINAL_DIR / ZIP_NAME

ARCHIVE_ROOT_NAME = "Atul_Kumar_124ad0020_Industry4.0_Submission"

def build_and_verify_zip():
    print(f"Building final submission ZIP archive: {ZIP_PATH}...")

    # Staging directory
    staging_dir = SUBMISSION_DIR / ARCHIVE_ROOT_NAME
    if staging_dir.exists():
        shutil.rmtree(staging_dir)
    staging_dir.mkdir(parents=True, exist_ok=True)

    # Copy 01_Project_Report
    shutil.copytree(SUBMISSION_DIR / "01_Project_Report", staging_dir / "01_Project_Report")
    print("  Staged 01_Project_Report/")

    # Copy 02_Presentation
    shutil.copytree(SUBMISSION_DIR / "02_Presentation", staging_dir / "02_Presentation")
    print("  Staged 02_Presentation/")

    # Copy 03_Program_Files
    shutil.copytree(SUBMISSION_DIR / "03_Program_Files", staging_dir / "03_Program_Files")
    print("  Staged 03_Program_Files/")

    # Create ZIP archive
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()

    file_manifest = []
    print("Compressing archive...")
    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zipf:
        for root, dirs, files in os.walk(staging_dir):
            for file in files:
                full_path = Path(root) / file
                # Relative path from staging_dir parent to maintain root folder
                arc_name = full_path.relative_to(SUBMISSION_DIR)
                zipf.write(full_path, arc_name)
                file_manifest.append(str(arc_name))

    zip_size_bytes = os.path.getsize(ZIP_PATH)
    zip_size_mb = zip_size_bytes / (1024 * 1024)
    print(f"Archive created: {zip_size_bytes:,} bytes ({zip_size_mb:.2f} MB)")
    print(f"Total files in archive: {len(file_manifest)}")

    # Clean up staging directory
    shutil.rmtree(staging_dir)

    # Verification: Extract to temporary folder
    temp_verify_dir = SUBMISSION_DIR / "temp_verification"
    if temp_verify_dir.exists():
        shutil.rmtree(temp_verify_dir)
    temp_verify_dir.mkdir(parents=True, exist_ok=True)

    print("Verifying archive extraction integrity...")
    with zipfile.ZipFile(ZIP_PATH, "r") as zipf:
        bad_file = zipf.testzip()
        if bad_file:
            raise RuntimeError(f"Corrupt file detected in archive: {bad_file}")
        zipf.extractall(temp_verify_dir)

    extracted_files = list(temp_verify_dir.rglob("*"))
    extracted_file_count = len([f for f in extracted_files if f.is_file()])
    print(f"Successfully extracted and verified {extracted_file_count} files!")

    # Verify critical deliverables exist inside extraction
    extracted_root = temp_verify_dir / ARCHIVE_ROOT_NAME
    expected_critical = [
        extracted_root / "01_Project_Report" / "PlantSathi_AI_Project_Report.pdf",
        extracted_root / "01_Project_Report" / "PlantSathi_AI_Project_Report.docx",
        extracted_root / "02_Presentation" / "PlantSathi_AI_Presentation.pptx",
        extracted_root / "03_Program_Files" / "app.py",
        extracted_root / "03_Program_Files" / "requirements.txt",
        extracted_root / "03_Program_Files" / "README.md",
        extracted_root / "03_Program_Files" / "examples" / "Pump_P101_Operation_Manual.pdf"
    ]

    for crit in expected_critical:
        if not crit.exists():
            raise FileNotFoundError(f"Verification FAILED: Missing {crit.name} in extracted archive!")
        print(f"  Verified: {crit.relative_to(temp_verify_dir)} ({os.path.getsize(crit):,} bytes)")

    # Cleanup temp verification directory
    shutil.rmtree(temp_verify_dir)
    print("Verification completed successfully. Archive is 100% sound.")

    # Save manifest
    manifest_path = SUBMISSION_DIR / "ARCHIVE_FILE_MANIFEST.txt"
    with open(manifest_path, "w", encoding="utf-8") as f:
        f.write(f"PLANTSATHI AI - SUBMISSION ARCHIVE FILE MANIFEST\n")
        f.write(f"Archive: {ZIP_NAME}\n")
        f.write(f"Size: {zip_size_bytes:,} bytes ({zip_size_mb:.2f} MB)\n")
        f.write(f"Total Files: {len(file_manifest)}\n")
        f.write(f"Status: 100% CRC32 Verified & Tested\n")
        f.write("=" * 70 + "\n\n")
        for item in sorted(file_manifest):
            f.write(f"{item}\n")
    print(f"Saved archive manifest to {manifest_path}")

if __name__ == "__main__":
    build_and_verify_zip()
