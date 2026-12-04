# Contributing Guidelines & Core Contributors

Thank you for your interest in contributing to the Parallel Video Transcoder project!

## Core Team
* **George Njunge** ([@GeoNjunge](https://github.com/GeoNjunge)) - Project Creator & Maintainer

## How to Contribute

1. **Fork the Repository**: Create your own copy of the project on GitHub.
2. **Clone & Branch**:
```bash
git clone https://github.com/GeoNjunge/parallel-video-transcoder.git
cd parallel-video-transcoder
git checkout -b feature/your-feature-name
```

3. **Environment Setup**:

`setup.py` has no `[dev]` extra. Install the requirements, then the package itself. A `.env` file is optional; see `.env.example` if you want a default `DRIVE_PATH`.

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install -e .
```
4. **Make Changes & Test**: Ensure code quality and run tests locally before submitting.
5. **Submit a Pull Request**: Push your branch to GitHub and submit a PR against `main`.