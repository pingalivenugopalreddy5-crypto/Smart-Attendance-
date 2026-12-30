# RollCall – AI-Powered Smart Attendance System

An AI-powered, real-time classroom attendance management system that uses facial recognition, passive liveness detection, and multi-frame verification to automate student attendance.

RollCall is designed to operate on ordinary laptops without requiring a dedicated GPU or continuous internet connectivity.

## 1. Project Overview

Traditional attendance management systems involve manual roll calls, paper-based records, and biometric devices. These methods can be time-consuming and susceptible to proxy attendance.

RollCall addresses these challenges by using computer vision and artificial intelligence to identify registered students through a live camera feed and automatically update their attendance records.

The system provides a centralized faculty dashboard for student registration, attendance management, session tracking, and report generation.

## 2. Objectives

- Automate classroom attendance using facial recognition.
- Reduce manual attendance-taking time.
- Minimize proxy attendance through anti-spoofing techniques.
- Support multiple-face detection and recognition.
- Maintain permanent attendance records.
- Improve computational efficiency on resource-constrained devices.
- Support offline attendance management.
- Provide subject-wise attendance analysis.

## 3. Features

### Student Management

- Student registration
- Unique roll number validation
- Class and section management
- Facial enrollment
- Face re-enrollment
- Face template deletion
- Student archiving
- Student search functionality

### AI-Based Attendance

- Real-time face detection
- Multiple-face detection
- Face recognition
- Face quality verification
- Passive anti-spoofing
- Multi-frame identity verification
- Automatic attendance marking
- Unknown face rejection
- Duplicate attendance prevention
- Adaptive face processing
- Background AI processing

### Session Management

- Subject-wise attendance sessions
- Class-wise attendance management
- Continuous camera scanning
- 15-second attendance scanning
- 30-second attendance scanning
- Live attendance status updates
- Manual attendance corrections
- Session finalization
- Attendance change history

### Attendance Reports

- Student-wise attendance
- Subject-wise attendance
- Attendance percentage calculation
- Historical attendance records
- Excel export
- CSV export
- PDF export

### Camera Support

- Laptop webcam
- External USB webcam
- RTSP IP camera integration
- Balanced processing mode
- More Detail processing mode

## 4. Technology Stack

| Component | Technology |
|-----------|------------|
| Frontend | React |
| Programming Language | TypeScript |
| Backend | Python |
| Backend Framework | FastAPI |
| Database | SQLite |
| Computer Vision | OpenCV |
| Face Detection | YuNet |
| Face Recognition | SFace |
| Anti-Spoofing | MiniFASNet V2 |
| AI Inference | ONNX Runtime and OpenCV DNN |
| Numerical Computing | NumPy |
| API Server | Uvicorn |
| Excel Generation | OpenPyXL |
| PDF Generation | ReportLab |
| Frontend Build Tool | esbuild |
| Testing | Pytest |

## 5. System Architecture

```mermaid
flowchart TD
    A[Webcam or CCTV] --> B[Frame Acquisition]

    B --> C[Live Camera Preview]
    B --> D[Background AI Processing]

    D --> E[YuNet Face Detection]
    E --> F[Face Quality Verification]

    F --> G[SFace Feature Extraction]
    G --> H[Face Embedding Comparison]

    H --> I[MiniFASNet Anti-Spoofing]
    I --> J[Multi-Frame Verification]

    J --> K[Attendance Decision Engine]

    K --> L[SQLite Database]

    L --> M[Faculty Dashboard]
    L --> N[Attendance Reports]
    L --> O[Session History]
```

## 6. Working Methodology

### Step 1 – Student Registration

Faculty registers students using the following information.

- Student name
- Roll number
- Class or section

The system validates the roll number to prevent duplicate registration.

### Step 2 – Facial Enrollment

Once a student is registered, faculty can enroll the student's face with consent.

The system performs the following operations.

1. Captures a facial image using the webcam.
2. Detects the face using YuNet.
3. Verifies facial image quality.
4. Aligns the detected face.
5. Extracts facial features using SFace.
6. Generates a 128-dimensional face embedding.
7. Normalizes the embedding.
8. Stores the embedding in SQLite.

Original facial photographs are not permanently stored by the application.

### Step 3 – Session Creation

Faculty creates an attendance session by selecting:

- Class
- Subject

The system retrieves the registered students belonging to the selected class and creates attendance records for the session.

### Step 4 – Camera Initialization

When faculty clicks Start Camera:

- The webcam is initialized.
- The live video feed is displayed.
- Previously unseen students are initially marked Absent.
- Background AI processing begins.

### Step 5 – Face Detection

YuNet detects multiple faces within the captured frame.

Each detected face contains information such as:

- Bounding box coordinates
- Facial landmarks
- Detection confidence

The system processes facial regions directly without requiring full-body person detection.

### Step 6 – Face Quality Verification

Before performing recognition, the system verifies the quality of each detected face.

Quality verification includes:

- Minimum face dimensions
- Image brightness
- Image sharpness
- Blur detection
- Face visibility
- Boundary verification

Faces that fail quality verification are excluded from recognition for that observation.

### Step 7 – Face Recognition

SFace extracts a numerical representation of the detected face.

The generated embedding is compared with registered student embeddings using cosine similarity.

The mathematical representation of cosine similarity is:

$$
Similarity(A,B) =
\frac{A \cdot B}{\|A\|\|B\|}
$$

Where:

- A represents the registered student embedding.
- B represents the live facial embedding.

A higher similarity score indicates a closer facial match.

The system also evaluates the difference between the highest and second-highest similarity scores to reduce ambiguous identity matches.

### Step 8 – Anti-Spoofing

MiniFASNet V2 performs passive facial liveness verification.

This component is intended to reduce proxy attendance attempts involving:

- Printed photographs
- Mobile screen photographs
- Video replay attacks

The system rejects observations that fail the configured liveness threshold.

Anti-spoofing effectiveness requires further real-world experimental validation.

### Step 9 – Multi-Frame Verification

The system evaluates multiple facial observations before automatically marking attendance.

Verification considers:

- Repeated identity matches
- Face position consistency
- Observation duration
- Face quality
- Liveness verification

At least three consistent observations over a minimum duration of 0.55 seconds are required for automatic attendance marking.

### Step 10 – Automatic Attendance Marking

Once a registered student successfully passes the verification process, the attendance status automatically changes from Absent to Present.

The faculty dashboard updates without requiring a page refresh.

## 7. Attendance Decision Workflow

```mermaid
flowchart TD
    A[Start Webcam] --> B[Initialize Unseen Students as Absent]

    B --> C[Detect Faces]

    C --> D{Valid Face Quality?}

    D -->|No| C
    D -->|Yes| E[Extract Face Embedding]

    E --> F{Registered Face Match?}

    F -->|No| G[Unknown or Ambiguous Face]

    F -->|Yes| H{Liveness Passed?}

    H -->|No| I[Reject Observation]

    H -->|Yes| J{Multi-Frame Verification Passed?}

    J -->|No| C

    J -->|Yes| K{Manual Decision Exists?}

    K -->|Yes| L[Preserve Faculty Decision]

    K -->|No| M[Mark Present]

    M --> N[Update Database]
    N --> O[Update Dashboard]
```

## 8. AI Models Used

### 8.1 YuNet – Face Detection

YuNet is a lightweight face detection model designed for efficient computer vision applications.

Responsibilities:

- Multiple-face detection
- Facial landmark extraction
- Face localization
- Bounding box generation

Advantages:

- Low computational requirements
- CPU-friendly inference
- Lightweight model architecture
- OpenCV integration

### 8.2 SFace – Face Recognition

SFace is a deep learning-based facial recognition model that converts facial images into numerical feature vectors.

Responsibilities:

- Facial feature extraction
- Face embedding generation
- Identity comparison
- Registered student identification

Each facial embedding contains 128 numerical dimensions.

### 8.3 MiniFASNet V2 – Anti-Spoofing

MiniFASNet V2 is a lightweight facial anti-spoofing model.

Responsibilities:

- Passive liveness classification
- Presentation attack detection
- Additional identity verification

The model operates on an expanded facial region resized to 80 × 80 pixels.

## 9. AI Configuration

| Parameter | Current Value |
|-----------|---------------|
| Face embedding dimensions | 128 |
| Face detection threshold | 0.82 |
| Face recognition threshold | 0.50 |
| Identity similarity margin | 0.09 |
| Liveness threshold | 0.80 |
| Minimum attendance face size | 60 × 60 pixels |
| Minimum enrollment face size | 110 × 110 pixels |
| Minimum verification observations | 3 |
| Minimum verification duration | 0.55 seconds |
| Initial face processing budget | 4 |
| Minimum faces processed per cycle | 1 |
| Maximum faces processed per cycle | 8 |
| Balanced detector width limit | 768 pixels |
| More Detail detector width limit | 1152 pixels |

These thresholds are experimental configuration values and should be calibrated through real-world classroom testing.

## 10. Performance Optimization Techniques

### 10.1 Independent Camera Rendering

The live camera preview operates independently of AI inference.

This allows the webcam video to continue rendering while facial recognition calculations are performed in the background.

### 10.2 Removal of Full-Body Detection

Traditional computer vision attendance pipelines may perform person detection before facial detection.

RollCall directly performs face detection using YuNet, eliminating an additional full-body detection stage.

### 10.3 Adaptive Face Processing

The system dynamically adjusts the number of facial regions processed during each AI cycle.

The processing budget depends on the inference latency.

| Processing Latency | Action |
|-------------------|--------|
| Below 130 ms | Increase processing budget |
| Between 130 and 240 ms | Maintain processing budget |
| Above 240 ms | Reduce processing budget |

The processing budget ranges from one to eight faces per cycle.

### 10.4 Rotational Face Scheduling

When the number of detected faces exceeds the current processing budget, the system rotates through the remaining facial regions across subsequent processing cycles.

For example, if ten valid faces are detected and the processing budget is four, the system evaluates subsets of those faces across multiple cycles.

### 10.5 Controlled Frame Submission

The frontend submits one AI processing request at a time.

A new frame is submitted after completion of the previous request, preventing unnecessary accumulation of pending inference requests.

### 10.6 Face Embedding Storage

Registered facial features are stored as normalized numerical embeddings.

This reduces the need to repeatedly process original registration photographs.

### 10.7 Local AI Processing

AI inference and attendance management operate locally, reducing dependency on cloud infrastructure and external AI services.

## 11. Attendance Management

The system supports the following attendance states.

| Status | Description |
|--------|-------------|
| Unseen | Student has not yet been evaluated |
| Present | Student has been verified or manually marked present |
| Absent | Student has not been recognized or has been marked absent |
| Late | Student arrived after the expected time and was marked late |
| Excused | Student has an approved exemption |
| Review | Recognition result requires faculty verification |

### Attendance Rules

- Each student has one attendance record per session.
- Previously unseen students are marked Absent when the webcam starts.
- Verified students automatically become Present.
- Present students remain Present when they leave the camera frame.
- Restarting the camera preserves attendance records.
- Manual faculty corrections are preserved.
- Finalized attendance modifications require a correction reason.
- Unresolved attendance records must be reviewed before finalization.

A student remaining unrecognized does not necessarily indicate physical absence. Faculty should verify provisional absences.

## 12. Multiple Student Recognition

RollCall supports detecting multiple students within a single camera frame.

Example classroom scenario:

| Student | Initial Status | Recognition Result | Updated Status |
|---------|----------------|--------------------|----------------|
| Student 1 | Absent | Verified | Present |
| Student 2 | Absent | Verified | Present |
| Student 3 | Absent | Unknown | Absent |
| Student 4 | Absent | Verified | Present |
| Student 5 | Absent | Low face quality | Absent |
| Student 6 | Absent | Verified | Present |
| Student 7 | Absent | Verified | Present |
| Student 8 | Absent | Liveness failed | Absent |
| Student 9 | Absent | Verified | Present |
| Student 10 | Absent | Verified | Present |

This table illustrates the expected application workflow. It does not represent measured experimental results.

## 13. Database Architecture

The project uses SQLite for permanent local data storage.

Database location:

```text
private/register.sqlite3
```

### Students Table

| Column | Description |
|--------|-------------|
| roll | Unique student roll number |
| name | Student name |
| cohort | Class or section |
| face | Facial embedding |
| consent | Enrollment consent timestamp |
| active | Student account status |

### Lectures Table

| Column | Description |
|--------|-------------|
| id | Unique session identifier |
| subject | Subject name |
| cohort | Class or section |
| started | Session starting timestamp |
| finished | Session completion timestamp |

### Marks Table

| Column | Description |
|--------|-------------|
| lecture | Session identifier |
| roll | Student roll number |
| name | Student name |
| status | Attendance status |
| method | Attendance marking method |
| changed | Last modification timestamp |
| note | Correction reason |

### Changes Table

| Column | Description |
|--------|-------------|
| lecture | Session identifier |
| roll | Student roll number |
| old | Previous attendance status |
| new | Updated attendance status |
| reason | Modification reason |
| stamp | Modification timestamp |

### Webcam Runs Table

| Column | Description |
|--------|-------------|
| lecture | Session identifier |
| source | Active webcam scan identifier |

## 14. Project Structure

```text
RollCall/
│
├── web/
│   ├── index.tsx
│   ├── style.css
│   └── css.d.ts
│
├── dist/
│   ├── index.html
│   ├── app.js
│   └── app.css
│
├── models/
│   ├── yunet.onnx
│   ├── sface.onnx
│   ├── minifas.onnx
│   ├── PAD.md
│   └── Model license files
│
├── private/
│   └── register.sqlite3
│
├── tests/
│   └── test_app.py
│
├── notices/
│
├── server.py
├── vision.py
├── camera.py
├── benchmark.py
├── requirements.txt
├── package.json
├── package-lock.json
├── tsconfig.json
├── Start-Windows.cmd
├── START-HERE.md
├── EVALUATION.md
├── SOURCES.md
├── synthetic.json
├── .gitignore
└── README.md
```

The private directory and database are generated locally during application execution.

## 15. Installation and Setup

### Prerequisites

- Python 3.11 or 3.12
- Windows 10/11 or compatible operating system
- Webcam
- Google Chrome or Microsoft Edge
- Internet connection for initial dependency installation

A dedicated GPU is not required.

### Method 1 – Windows Launcher

1. Download and extract the project.
2. Install Python.
3. Open the project directory.
4. Double-click Start-Windows.cmd.
5. Wait for dependency installation.
6. Allow camera permissions in the browser.

### Method 2 – Manual Installation

Create a virtual environment.

```powershell
py -3.12 -m venv .venv
```

Install dependencies.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Start the application.

```powershell
.\.venv\Scripts\python.exe server.py
```

The server generates a private localhost URL and opens the faculty dashboard.

### Frontend Development

Node.js is required only when modifying and rebuilding the frontend.

```bash
npm ci
```

```bash
npx tsc
```

```bash
npm run build
```

## 16. API Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | /api/state | Retrieve application data |
| POST | /api/students | Register student |
| DELETE | /api/students/{roll} | Archive student |
| POST | /api/enroll/{roll} | Register facial embedding |
| DELETE | /api/enroll/{roll} | Delete facial embedding |
| POST | /api/lectures | Create attendance session |
| POST | /api/webcam/{i}/start | Initialize webcam attendance |
| POST | /api/scan/{i} | Process facial recognition |
| PUT | /api/marks/{i}/{roll} | Update attendance |
| POST | /api/finish/{i} | Finalize attendance |
| GET | /api/export/{i}/{fmt} | Export attendance reports |
| GET | /api/cctv | Retrieve CCTV frame |

All application API endpoints require the local faculty authorization token.

## 17. Attendance Percentage Calculation

Attendance percentage is calculated using the following formula.

$$
Attendance =
\frac{Present + Late}{Present + Late + Absent}
\times 100
$$

Excused sessions are excluded from the calculation.

### Example

| Attendance Type | Count |
|-----------------|-------|
| Present | 15 |
| Late | 1 |
| Absent | 4 |
| Excused | 2 |

$$
Attendance = \frac{15+1}{15+1+4}\times100
$$

$$
Attendance = 80\%
$$

Only finalized sessions are considered in attendance reports.

## 18. Testing and Validation

RollCall includes automated testing for application functionality and attendance decision rules.

### Testing Coverage

- API authorization
- Student registration
- Enrollment consent
- Face embedding deletion
- Database persistence
- Session management
- Face recognition model execution
- Liveness rejection
- Duplicate frame prevention
- Identity conflict handling
- Automatic attendance marking
- Webcam restart handling
- Manual attendance override protection
- Report generation

### Current Testing Results

| Test | Result |
|------|--------|
| Automated test cases | 16 |
| Passed test cases | 16 |
| Failed test cases | 0 |
| AI model execution | Passed |
| Simulated webcam workflow | Passed |
| Database persistence | Passed |
| CSV export | Passed |
| Excel export | Passed |
| PDF export | Passed |
| Real classroom accuracy | Pending |
| Physical CCTV testing | Pending |
| Large classroom scalability | Pending |
| Real-world spoof resistance | Pending |

Some automated tests use simulated detection and recognition results.

### Running Tests

```powershell
.\.venv\Scripts\python.exe -m pip install pytest httpx
```

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

## 19. Performance Benchmarking

The project includes a dedicated benchmarking script for measuring AI inference performance.

### Synthetic Benchmark

```powershell
.\.venv\Scripts\python.exe benchmark.py
```

### Webcam Benchmark

```powershell
.\.venv\Scripts\python.exe benchmark.py --source 0 --frames 100
```

### High-Detail Benchmark

```powershell
.\.venv\Scripts\python.exe benchmark.py --source 0 --frames 100 --detail
```

### Performance Metrics

- Average inference latency
- Median inference latency
- 95th percentile latency
- Average detected face count
- Average processed face count

### Initial Synthetic Benchmark Results

| Metric | Result |
|--------|--------|
| Test environment | Linux |
| OpenCV version | 4.14.0 |
| Timed frames | 30 |
| Average processing latency | 89.49 ms |
| Median processing latency | 87.76 ms |
| 95th percentile latency | 100.56 ms |

These results were obtained using synthetic input with one forced test crop per frame.

They verify model execution and do not establish real-world classroom performance, recognition accuracy, or webcam FPS.

## 20. Privacy and Security

The system incorporates the following privacy-conscious design decisions.

- Local facial recognition processing
- Numerical facial embedding storage
- Temporary image processing
- No permanent storage of original facial photographs
- Consent-based facial enrollment
- Manual attendance alternative
- Face template deletion
- Local access token authentication
- Attendance correction history
- Local database storage

Facial embeddings are sensitive biometric information.

The current SQLite database is not encrypted by the application. Device encryption, appropriate access restrictions, secure backups, institutional approval, and data retention policies are recommended before deployment.

The private directory must never be uploaded to public repositories.

## 21. Current Limitations

- Recognition performance depends on camera quality.
- Poor lighting may reduce verification accuracy.
- Distant students may have insufficient facial resolution.
- Face occlusion can prevent successful recognition.
- Large classrooms require further performance evaluation.
- Passive anti-spoofing requires real-world validation.
- Students leaving the classroom after recognition remain marked Present.
- The application currently supports a single faculty workspace.
- Automatic CCTV attendance requires further development.
- Facial recognition accuracy has not been established through a large-scale dataset evaluation.

## 22. Research Contributions Under Evaluation

The project explores the following techniques for computationally efficient attendance management.

- Face-only detection architecture
- Adaptive inference scheduling
- Rotational multi-face processing
- Independent camera rendering
- Multi-frame identity consensus
- Lightweight facial recognition
- Local biometric processing
- Passive liveness verification
- Resource-aware AI inference

The effectiveness and novelty of these techniques must be established through comparative experiments and literature review.

### Proposed Research Title

**An Adaptive and Computationally Efficient Multi-Face Attendance System with Liveness Verification for Resource-Constrained Classroom Environments**

### Proposed Experimental Evaluation

| Evaluation Metric | Purpose |
|-------------------|---------|
| Recognition accuracy | Measure correct student identification |
| False acceptance rate | Measure incorrect identity acceptance |
| False rejection rate | Measure rejection of genuine students |
| Inference latency | Measure AI processing time |
| Camera FPS | Measure preview smoothness |
| CPU utilization | Measure computational requirements |
| RAM utilization | Measure memory consumption |
| Spoof detection rate | Evaluate presentation attack resistance |
| Classroom scalability | Evaluate increasing student counts |
| Time to attendance | Measure time required for successful marking |
| Manual intervention rate | Measure faculty correction requirements |

## 23. Future Enhancements

- [ ] Intel OpenVINO acceleration
- [ ] Improved facial recognition accuracy
- [ ] Advanced temporal liveness detection
- [ ] Active challenge-response verification
- [ ] Multi-angle facial enrollment
- [ ] Multiple CCTV camera integration
- [ ] Automatic late arrival detection
- [ ] Early departure detection
- [ ] Continuous student presence monitoring
- [ ] Automatic timetable integration
- [ ] Faculty authentication
- [ ] Student login dashboard
- [ ] Administrator dashboard
- [ ] Attendance dispute management
- [ ] Attendance shortage notifications
- [ ] Email notifications
- [ ] Database encryption
- [ ] Cloud synchronization
- [ ] College ERP integration
- [ ] Mobile application
- [ ] Large-scale classroom benchmarking

## 24. Version History

### Version 1.0

- Initial project development
- React faculty dashboard
- FastAPI backend
- SQLite database
- Student registration
- Facial enrollment
- Multi-face detection
- Face recognition
- Passive liveness verification
- AI-assisted attendance review
- Report generation
- Independent camera rendering

### Version 1.1

- Automatic webcam attendance marking
- Initial provisional Absent status
- Automatic transition from Absent to Present
- Live attendance panel updates
- Webcam restart protection
- Manual attendance override protection
- Updated webcam anti-spoofing preprocessing
- Improved attendance status visualization
- Additional automated tests
- Existing database compatibility

## 25. References

- [OpenCV](https://opencv.org/)
- [OpenCV Zoo](https://github.com/opencv/opencv_zoo)
- [YuNet Face Detection](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet)
- [SFace Recognition](https://github.com/opencv/opencv_zoo/tree/main/models/face_recognition_sface)
- [Silent Face Anti-Spoofing](https://github.com/minivision-ai/Silent-Face-Anti-Spoofing)
- [ONNX Runtime](https://onnxruntime.ai/)
- [FastAPI](https://fastapi.tiangolo.com/)
- [React](https://react.dev/)
- [SQLite](https://www.sqlite.org/)

Third-party models and libraries retain their respective licenses.

Refer to SOURCES.md and the included model license files for additional information.

---

## Project Information

**Project Name:** RollCall

**Project Type:** AI-Powered Smart Attendance Management System

**Current Version:** 1.1

**Domain:** Artificial Intelligence, Computer Vision, Machine Learning and Education Technology

**Architecture:** Local-First AI Application

**Development Status:** Functional Prototype – Under Active Development

**Primary Goal:** Develop an affordable, computationally efficient and reliable classroom attendance system capable of operating on ordinary laptops and compatible CCTV infrastructure.
