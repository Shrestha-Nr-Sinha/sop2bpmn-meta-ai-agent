import os
import json
from dotenv import load_dotenv
from agents.text_extractor import extract_content
from agents.process_agent import ProcessAgent
from agents.bpmn_generator import generate_bpmn_xml

# Load Env
load_dotenv()

def main():
    # 1. Setup paths
    input_folder = "input"
    output_folder = "output"

    # Find the first file in the input folder
    files = os.listdir(input_folder)
    if not files:
        print("No files found in /input folder!")
        return

    input_file_path = os.path.join(input_folder, files[0])
    print(f"Reading file: {input_file_path}...")

    # 2. Extract
    content = extract_content(input_file_path)

    # 3. Analyze (Get JSON)
    print("Analyzing process logic...")
    agent = ProcessAgent()
    process_json = agent.analyze_process(content)

    # Save Intermediate JSON (Good for debugging!)
    json_output_path = os.path.join(output_folder, "process.json")
    with open(json_output_path, 'w') as f:
        json.dump(process_json, f, indent=4)
    print(f"Process Logic saved to {json_output_path}")

    # 4. Generate BPMN (Get XML)
    print("Generating BPMN XML...")
    bpmn_xml = generate_bpmn_xml(process_json)

    # Save Final BPMN
    bpmn_output_path = os.path.join(output_folder, "process.bpmn")
    with open(bpmn_output_path, 'w') as f:
        f.write(bpmn_xml)

    print(f"DONE! BPMN file saved to {bpmn_output_path}")

if __name__ == "__main__":
    main()