from flask import Flask, render_template, send_from_directory
import os

app = Flask(__name__, static_folder='static', template_folder='.')

@app.route('/')
def index():
    return render_template('index-complete.html')

# Serve static files (CSS, JS, images, etc.)
@app.route('/static/<path:filename>')
def serve_static(filename):
    return send_from_directory('static', filename)

if __name__ == '__main__':
    # Create static directory if it doesn't exist
    if not os.path.exists('static'):
        os.makedirs('static')
    
    # Print the URL where the app is running
    print("\n🚀 Server starting...")
    print(f"🌐 Open http://localhost:5000 in your browser\n")
    
    # Run the app
    app.run(debug=True, port=5000)
