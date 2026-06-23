import os
import json
import sys
import subprocess
import argparse

def check_pandoc_available():
    """Checks if pandoc CLI is installed and available in system PATH."""
    try:
        result = subprocess.run(
            ["pandoc", "--version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        return result.returncode == 0
    except FileNotFoundError:
        return False

def compile_with_pandoc(config, combined_md_path):
    """Compiles the combined markdown using Pandoc and the template file."""
    output_path = config.get("output", "srs_document.docx")
    template_path = config.get("template", "template.docx")
    
    print(f"[Compiler] Pandoc is available. Using template file: '{template_path}'...")
    
    # Check if template file exists
    if not os.path.exists(template_path):
        print(f"[Compiler] Warning: Template file '{template_path}' not found on disk.")
        return False

    # Pandoc command:
    # pandoc input.md -o output.docx --reference-doc=template.docx --toc
    cmd = [
        "pandoc",
        combined_md_path,
        "-o", output_path,
        f"--reference-doc={template_path}",
        "--toc"
    ]
    
    try:
        print(f"[Compiler] Executing: {' '.join(cmd)}")
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if result.returncode == 0:
            print(f"[Compiler] Success! Compiled Word document generated at: '{output_path}'")
            return True
        else:
            print("[Compiler] Pandoc execution failed:")
            print(result.stderr)
            return False
    except Exception as e:
        print(f"[Compiler] Error executing Pandoc: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(description="Hybrid Markdown-to-Word SRS Compiler")
    parser.add_argument(
        "--config",
        default="srs_config.json",
        help="Path to the JSON configuration file (default: srs_config.json)"
    )
    args = parser.parse_args()

    # 1. Load Configuration
    if not os.path.exists(args.config):
        print(f"[Error] Configuration file '{args.config}' not found.")
        sys.exit(1)

    try:
        with open(args.config, "r", encoding="utf-8") as f:
            config = json.load(f)
    except Exception as e:
        print(f"[Error] Failed to parse JSON config: {e}")
        sys.exit(1)

    # Validate config fields
    files = config.get("files", [])
    if not files:
        print("[Error] No files list defined in configuration.")
        sys.exit(1)

    output_file = config.get("output", "srs_document.docx")
    template_file = config.get("template", "template.docx")

    # 2. Check if all markdown files exist
    print("[Compiler] Verifying markdown files...")
    missing_files = []
    for f_path in files:
        if not os.path.exists(f_path):
            missing_files.append(f_path)
            print(f"  - Missing: {f_path}")
        else:
            print(f"  - Found: {f_path}")

    if missing_files:
        print(f"[Error] Compilation aborted. {len(missing_files)} file(s) are missing.")
        sys.exit(1)

    # 3. Check for Pandoc & Template conditions
    pandoc_available = check_pandoc_available()
    template_exists = os.path.exists(template_file) if template_file else False

    # 4. Compile Route Decision
    if pandoc_available and template_exists:
        # Create a combined markdown file for Pandoc
        combined_md_path = "temp_combined_srs.md"
        print(f"[Compiler] Merging files for Pandoc compilation into '{combined_md_path}'...")
        try:
            with open(combined_md_path, "w", encoding="utf-8") as outfile:
                for idx, f_path in enumerate(files):
                    with open(f_path, "r", encoding="utf-8") as infile:
                        outfile.write(infile.read())
                    # Insert a page break marker and spaces between files
                    if idx < len(files) - 1:
                        outfile.write("\n\n\\newpage\n\n")
            
            success = compile_with_pandoc(config, combined_md_path)
            
            # Clean up temp file
            if os.path.exists(combined_md_path):
                os.remove(combined_md_path)
            
            if success:
                sys.exit(0)
            else:
                print("[Compiler] Pandoc compilation failed. Falling back to python-docx builder...")
        except Exception as e:
            print(f"[Compiler] Failed to merge files for Pandoc: {e}")
            print("[Compiler] Falling back to python-docx builder...")
            if os.path.exists(combined_md_path):
                os.remove(combined_md_path)

    # 5. Programmatic Fallback Route (python-docx builder)
    print("\n[Compiler] >>> ROUTE: Programmatic python-docx builder <<<")
    if not template_exists:
        print(f"[Compiler] Reason: Template file '{template_file}' not found.")
    elif not pandoc_available:
        print("[Compiler] Reason: Pandoc CLI is not installed or not in system PATH.")

    try:
        # Import the python_builder module and run it
        import python_builder
        success = python_builder.build_document(config)
        if success:
            print(f"[Compiler] Success! Beautiful Word document generated at: '{output_file}' (Programmatic Build)")
            sys.exit(0)
        else:
            print("[Error] Programmatic compilation failed.")
            sys.exit(1)
    except Exception as e:
        print(f"[Error] Failed to execute programmatic compiler: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
