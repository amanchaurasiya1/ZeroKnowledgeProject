from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import subprocess
from datetime import datetime

app = Flask(__name__)
CORS(app, origins=["http://localhost:3000"])

UPLOAD_FOLDER = '/home/amanunix/projects/blockchain_project/backend/data/'
CHAIN_DIR = os.path.expanduser('~/multichain_data')
MULTICHAIN_LOC = '/usr/local/bin/'

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

@app.route('/files', methods=['GET'])
def list_files():
    try:
        files = os.listdir(UPLOAD_FOLDER)
        files_info = []

        for f in files:
            file_path = os.path.join(UPLOAD_FOLDER, f)
            files_info.append({
                'name': f,
                'size_kb': round(os.path.getsize(file_path) / 1024, 2),
                'uploaded_at': datetime.fromtimestamp(os.path.getmtime(file_path)).strftime('%Y-%m-%d %H:%M:%S')
            })

        return jsonify({'status': 'success', 'files': files_info}), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/upload', methods=['POST'])
def upload_file():
    print("Upload request received", flush=True)
    if 'genomicFile' not in request.files:
        return jsonify({'status': 'error', 'message': 'No file part'}), 400

    file = request.files['genomicFile']
    if file.filename == '':
        return jsonify({'status': 'error', 'message': 'No selected file'}), 400

    save_path = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(save_path)
    print(f"File saved at: {save_path}", flush=True)

    chain_name = 'myChain'

    try:
        result = subprocess.run([
            'python3',
            '/home/amanunix/projects/blockchain_project/backend/scripts/buildChain.py',
            save_path,
            '-cn', chain_name,
            '-ml', MULTICHAIN_LOC,
            '-dr', CHAIN_DIR
        ], capture_output=True, text=True)

        print("buildChain.py stdout:", result.stdout, flush=True)
        print("buildChain.py stderr:", result.stderr, flush=True)

        if result.returncode != 0:
            return jsonify({
                'status': 'error',
                'file': file.filename,
                'message': f'Error inserting data: {result.stderr}',
                'stdout': result.stdout,
                'stderr': result.stderr
            }), 500
        else:
            return jsonify({
                'status': 'success',
                'file': file.filename,
                'message': 'File inserted successfully!',
                'stdout': result.stdout,
                'stderr': result.stderr
            }), 200

    except Exception as e:
        return jsonify({'status': 'error', 'message': f'Exception: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000, use_reloader=False)
