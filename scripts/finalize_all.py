import os
import sys
import glob
# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shared.report_generator import ReportGenerator

def finalize_all(reports_dir="reports"):
    generator = ReportGenerator()
    
    # Find all markdown files in reports directory
    md_files = glob.glob(os.path.join(reports_dir, "*.md"))
    
    for md_path in md_files:
        print(f"Finalizing {md_path}...")
        # 1. Sanitize (Remove leftover tags)
        generator.finalize_report(md_path)
        
        # 2. Trigger PDF (Since we are in a script, we can't call the MCP tool directly, 
        # but we can print the request for Antigravity)
        print(f"[[NATIVE_PDF_REQUEST: {{\"md_path\": \"{md_path}\" \"ind_path\": \"\"}}]]")

if __name__ == "__main__":
    finalize_all()
