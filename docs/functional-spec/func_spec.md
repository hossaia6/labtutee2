# School of Computing
## CSC1097 Year 4 Functional Specification

**Project Title:** Advanced Lab Tutee Queueing System  
**Student 1 Name:** Ashraful Hossain **ID:** 22444602  
**Student 2 Name:** Muhammad Saud Memon **ID:** 22379536  
**Project Supervisor:** John McKenna  
**Date Finished Working on Functional Specification:** 10/11/2025  


---

## Table of Contents
1. Introduction
2. General Description
3. Specific Requirements
4. System Architecture
5. High-Level Design
6. Preliminary Schedule
7. Appendices

---

## 1. Introduction

### 1.1 Purpose
The Advanced Lab Tutee Queueing System builds upon the foundation established in Year 3, introducing critical enhancements to security, user experience, and data analytics. This evolution addresses identified limitations in the original system, specifically: lack of tutor assignment transparency, insufficient security controls, absence of performance analytics, and inefficient student location mechanisms.

The enhanced system provides real-time queue management with WebSocket-powered instant updates, robust role-based access control preventing unauthorised dashboard access, integrated lab seating maps for efficient student location, comprehensive performance analytics for identifying struggling students, and improved transparency through tutor assignment visibility.

### 1.2 Scope
The system encompasses:
- **Enhanced Student Interface:** Real-time queue position, tutor assignment visibility, and room identification
- **Advanced Tutor Dashboard:** Dynamic queue management, visual seating maps, student help history, direct query resolution, and performance analytics
- **Security Layer:** Role-based access control (RBAC), secure authentication preventing URL manipulation, and content filtering
- **Analytics Module:** Student performance tracking, query type analysis, and tutor workload statistics
- **Real-Time Communication:** Django Channels/WebSockets for instant bi-directional updates

The system supports 50+ concurrent tutors and 1000+ students with 99.9% uptime, accessible via responsive web interface on desktops, laptops, tablets, and mobile devices.

### 1.3 Definitions, Acronyms, and Abbreviations
- **RBAC:** Role-Based Access Control for security management
- **WebSocket:** Protocol enabling real-time bi-directional communication
- **Django Channels:** Extension for Django to handle WebSockets and async tasks
- **ASGI:** Asynchronous Server Gateway Interface for async web servers
- **Session Hijacking:** Unauthorised access to user sessions
- **URL Manipulation:** Direct access attempts to restricted endpoints

### 1.4 References
- Django Channels Documentation for WebSocket implementation
- Django Security Best Practices for RBAC
- Bootstrap CSS Documentation for responsive UI
- PostgreSQL Official Documentation
- ISO/IEC 25010:2011 for system quality standards

### 1.5 Overview
This document details the enhanced system architecture, focusing on new features implemented in Year 4. Sections cover system improvements, security enhancements, real-time communication, analytics capabilities, and deployment strategies tested in live lab environments.

---

## 2. General Description

### 2.1 Product/System Functions
The enhanced system provides:

**Core Queue Management (Improved)**
- Real-time queue updates via WebSockets
- Tutor assignment display for students
- Direct query resolution by tutors without student action
- Priority handling for urgent requests

**Security Enhancements (New)**
- RBAC preventing unauthorised tutor dashboard access
- Secure session management with validation checks
- Content filtering for inappropriate text
- Two-factor authentication capability

**Lab Navigation (New)**
- Interactive seating maps for multiple lab configurations
- Real-time student location markers
- Visual indicators for queue status on maps
- Room identification display

**Analytics & Insights (New)**
- Student help frequency tracking
- Common query type identification
- Tutor workload distribution
- Session duration statistics
- Early intervention alerts for struggling students

### 2.2 User Characteristics and Objectives

**Students:**
- Objective: Receive timely assistance with transparent queue status
- Need visibility of assigned tutor and queue position
- Expect intuitive interface requiring minimal training
- Value fair, first-come-first-served ordering

**Tutors:**
- Objective: Efficiently manage assistance requests across multiple students
- Require tools to locate students quickly via seating maps
- Need access to student help history for context
- Value analytics for identifying students needing extra support

**Administrators:**
- Objective: Monitor system performance and student engagement
- Require comprehensive analytics and reporting
- Need user management and system configuration tools

### 2.3 Operational Scenarios

**Enhanced Normal Lab Session:**
1. Students join queue with question details and seat number
2. System assigns tutor and displays assignment to student
3. Tutor views queue with seating map overlay showing student locations
4. Tutor accesses student help history before providing assistance
5. Tutor resolves query directly from dashboard
6. System logs resolution time and updates analytics

**High-Volume Session with Analytics:**
1. Multiple tutors monitor queue dashboard
2. System displays real-time workload distribution
3. Analytics identify students with repeated queries
4. Tutors prioritise students flagged for extra attention
5. Post-session review highlights common problem areas

**Security Scenario:**
1. Non-tutor user attempts direct URL access to tutor dashboard
2. RBAC middleware validates user role and session
3. System denies access and logs attempt
4. User redirected to appropriate interface

### 2.4 Constraints
- **Real-Time Performance:** Sub-2-second response for all queue operations
- **Security Compliance:** GDPR adherence for student data protection
- **Network Dependency:** Stable connection required for WebSocket functionality
- **Browser Compatibility:** Modern browsers with WebSocket support
- **Scalability Testing:** Must validate performance under 100+ concurrent connections

### 2.5 Assumptions and Dependencies
- Institutional hosting infrastructure supports ASGI deployment
- Lab environments have stable network connectivity
- Devices support modern web browsers with WebSocket capability
- PostgreSQL database available for production deployment
- Django Channels layer (Redis) configured for message passing

---

## 3. Specific Requirements

### 3.1 External Actor Descriptions

| Actor | Description | System Interaction |
|-------|-------------|-------------------|
| Student | Lab participant seeking assistance | Joins queue, views tutor assignment, receives real-time updates |
| Tutor | Lab instructor managing assistance requests | Views queue with seating map, accesses student history, resolves queries, reviews analytics |
| Administrator | System overseer and configuration manager | Manages users, configures room layouts, accesses comprehensive analytics |
| WebSocket Service | Real-time communication layer | Broadcasts queue updates, tutor assignments, status changes |

### 3.2 Use Cases

#### 3.2.1 Student Views Assigned Tutor (New)

| Element | Description |
|---------|-------------|
| **Use Case** | Student Views Assigned Tutor |
| **Description** | Student sees which tutor is currently handling their request |
| **Actors** | Student, WebSocket Service |
| **Preconditions** | Student in queue, tutor assigned |
| **Main Flow** | 1. Student joins queue<br>2. System assigns available tutor<br>3. WebSocket broadcasts assignment<br>4. Student dashboard displays tutor name<br>5. Student receives real-time status updates |
| **Postconditions** | Student informed of assigned tutor and progress |
| **Exceptions** | No tutors available: student notified of wait time |

#### 3.2.2 Tutor Views Seating Map (New)

| Element | Description |
|---------|-------------|
| **Use Case** | Tutor Views Seating Map |
| **Description** | Tutor uses interactive seating map to locate students |
| **Actors** | Tutor |
| **Preconditions** | Tutor logged in, lab session active |
| **Main Flow** | 1. Tutor opens dashboard<br>2. System loads appropriate lab seating map<br>3. Map displays students in queue with seat markers<br>4. Tutor clicks student marker to view query details<br>5. Tutor navigates to student location |
| **Postconditions** | Tutor efficiently locates student |
| **Exceptions** | Seat number invalid: alert displayed on map |

#### 3.2.3 Tutor Resolves Query Directly (Enhanced)

| Element | Description |
|---------|-------------|
| **Use Case** | Tutor Resolves Query Directly |
| **Description** | Tutor marks query as resolved without requiring student action |
| **Actors** | Tutor, WebSocket Service |
| **Preconditions** | Tutor assisting student |
| **Main Flow** | 1. Tutor provides assistance<br>2. Tutor clicks "Resolve" on dashboard<br>3. System logs resolution time and outcome<br>4. WebSocket broadcasts update<br>5. Student removed from queue<br>6. Analytics updated |
| **Postconditions** | Query resolved, data logged, student notified |
| **Exceptions** | Incomplete resolution: tutor can add follow-up notes |

#### 3.2.4 Tutor Accesses Student History (New)

| Element | Description |
|---------|-------------|
| **Use Case** | Tutor Accesses Student History |
| **Description** | Tutor reviews student's past queries for context |
| **Actors** | Tutor |
| **Preconditions** | Tutor viewing queue, student has prior history |
| **Main Flow** | 1. Tutor selects student from queue<br>2. System displays student's query history<br>3. Tutor reviews past questions and resolutions<br>4. Tutor identifies patterns or recurring issues<br>5. Tutor provides informed assistance |
| **Postconditions** | Tutor has contextual understanding of student needs |
| **Exceptions** | No history available: system indicates first-time request |

#### 3.2.5 Administrator Reviews Analytics (New)

| Element | Description |
|---------|-------------|
| **Use Case** | Administrator Reviews Analytics |
| **Description** | Admin accesses performance data and student metrics |
| **Actors** | Administrator |
| **Preconditions** | Admin logged in, historical data exists |
| **Main Flow** | 1. Admin navigates to analytics dashboard<br>2. System displays metrics: common queries, tutor workload, student help frequency<br>3. Admin filters by date range or student<br>4. System identifies students needing extra support<br>5. Admin exports reports |
| **Postconditions** | Admin informed for intervention decisions |
| **Exceptions** | Insufficient data: system notifies minimum threshold required |

#### 3.2.6 Security Check on Dashboard Access (New)

| Element | Description |
|---------|-------------|
| **Use Case** | Security Check on Dashboard Access |
| **Description** | System validates user role before granting tutor dashboard access |
| **Actors** | Student/Tutor, RBAC Middleware |
| **Preconditions** | User attempts dashboard access |
| **Main Flow** | 1. User requests tutor dashboard URL<br>2. RBAC middleware checks user role<br>3. System validates session integrity<br>4. If tutor role confirmed, grant access<br>5. If not, deny and redirect to appropriate interface |
| **Postconditions** | Access granted only to authorised users |
| **Exceptions** | Session expired: redirect to login |

### 3.3 Use Case Diagram

```mermaid
graph TB
    Student((Student))
    Tutor((Tutor))
    Admin((Administrator))
    
    Student -->|joins| JQ[Join Queue]
    Student -->|views| VTA[View Tutor Assignment]
    Student -->|sees| VQP[View Queue Position]
    Student -->|identifies| VR[View Room Number]
    
    Tutor -->|views| VSM[View Seating Map]
    Tutor -->|accesses| VSH[View Student History]
    Tutor -->|manages| VQ[View Queue]
    Tutor -->|performs| RQ[Resolve Query]
    Tutor -->|checks| VA[View Analytics]
    
    Admin -->|configures| MU[Manage Users]
    Admin -->|reviews| VA2[View Analytics]
    Admin -->|sets up| CRL[Configure Room Layouts]
    
    subgraph "Enhanced Features"
        VTA
        VSM
        VSH
        VA
        CRL
    end
```

### 3.4 Activity Diagram: Enhanced Tutor Assistance Process

```mermaid
stateDiagram-v2
    [*] --> ViewQueue: Tutor logs in
    ViewQueue --> LoadSeatingMap: Accesses dashboard
    LoadSeatingMap --> SelectStudent: Identifies student location
    SelectStudent --> ViewHistory: Clicks student marker
    ViewHistory --> ProvideAssistance: Reviews past queries
    ProvideAssistance --> ResolveQuery: Completes help
    ResolveQuery --> LogOutcome: Marks resolved
    LogOutcome --> UpdateAnalytics: System logs data
    UpdateAnalytics --> [*]: Broadcasts update
    
    SelectStudent --> CheckSecurity: Invalid access attempt
    CheckSecurity --> DenyAccess: Non-tutor role
    DenyAccess --> [*]: Redirect to login
```

### 3.5 Sequence Diagram: Real-Time Queue Update

```mermaid
sequenceDiagram
    participant S as Student
    participant WS as WebSocket
    participant B as Backend
    participant DB as Database
    participant T as Tutor Dashboard
    
    S->>B: Join Queue Request
    B->>DB: Store Queue Entry
    DB-->>B: Confirm Stored
    B->>B: Assign Tutor
    B->>WS: Broadcast Queue Update
    WS-->>S: Send Tutor Assignment
    WS-->>T: Update Queue Display
    T->>B: Request Student History
    B->>DB: Fetch History
    DB-->>B: Return History
    B-->>T: Display History
    T->>B: Resolve Query
    B->>DB: Log Resolution
    B->>WS: Broadcast Resolution
    WS-->>S: Notify Completion
    WS-->>T: Remove from Queue
```

### 3.6 State Diagram: Student Queue Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> JoiningQueue: Submit request
    JoiningQueue --> InQueue: Successfully joined
    InQueue --> TutorAssigned: Tutor available
    TutorAssigned --> BeingHelped: Tutor accepts
    BeingHelped --> Resolved: Assistance complete
    BeingHelped --> NeedsFollowUp: Requires more help
    NeedsFollowUp --> InQueue: Re-queued
    Resolved --> SessionLogged: Data recorded
    SessionLogged --> [*]
    
    InQueue --> Idle: Student cancels
    TutorAssigned --> Idle: Student cancels
```

### 3.7 Performance Requirements
- **WebSocket Latency:** <500ms for all real-time updates
- **Queue Update Response:** <2 seconds for join/resolve operations
- **Dashboard Load Time:** <3 seconds for tutor dashboard with seating map
- **Analytics Generation:** <5 seconds for standard reports
- **Concurrent Users:** Support 100+ simultaneous WebSocket connections
- **Database Query Performance:** <1 second for student history retrieval
- **Availability:** 99.9% uptime during lab hours

### 3.8 Logical Database Requirements

**Enhanced Schema:**
- **Users Table:** Role field (student/tutor/admin), authentication tokens, session data
- **Queue Entries:** Student ID, tutor assignment, timestamp, seat number, room ID, status
- **Student History:** Query text, resolution notes, session duration, tutor ID, timestamp
- **Lab Configurations:** Room layouts, seat coordinates, capacity
- **Analytics Data:** Aggregated statistics, help frequency per student, common query types
- **Security Logs:** Access attempts, role validation results, session integrity checks

### 3.9 Design Constraints
- **Security Standards:** OWASP Top 10 compliance, HTTPS enforcement, CSRF protection
- **WebSocket Scaling:** Redis required for Django Channels layer in production
- **ASGI Deployment:** Hosting platform must support ASGI (e.g., Daphne, Uvicorn)
- **Browser Requirements:** WebSocket support (Chrome 16+, Firefox 11+, Safari 7+)
- **Mobile Responsiveness:** Bootstrap framework for consistent cross-device UI
- **Content Filtering:** Profanity check library integration for queue submissions
- **Backup Strategy:** Automated daily backups of PostgreSQL database

---

## 4. System Architecture

### 4.1 System Context Diagram

```mermaid
graph LR
    S[Student Browser] -->|HTTPS/WebSocket| SYS[Advanced Queue System]
    T[Tutor Browser] -->|HTTPS/WebSocket| SYS
    A[Admin Browser] -->|HTTPS| SYS
    SYS -->|Queries| DB[(PostgreSQL)]
    SYS -->|Pub/Sub| REDIS[Redis Channel Layer]
    SYS -->|Logs| LOG[Security Logs]
    
    subgraph "External Services"
        REDIS
        DB
        LOG
    end
```

### 4.2 Component Diagram

```mermaid
graph TB
    subgraph "Frontend Layer"
        STU[Student UI<br/>Bootstrap/JS]
        TUT[Tutor Dashboard<br/>Seating Map/Analytics]
        ADM[Admin Panel<br/>Django Admin]
    end
    
    subgraph "Communication Layer"
        WSS[WebSocket Server<br/>Django Channels]
        REST[REST API<br/>Django Views]
    end
    
    subgraph "Business Logic"
        QM[Queue Manager]
        SEC[RBAC Security]
        AN[Analytics Engine]
        SM[Seating Map Handler]
    end
    
    subgraph "Data Layer"
        DB[(PostgreSQL<br/>Database)]
        CACHE[Redis<br/>Channel Layer]
    end
    
    STU <-->|WebSocket| WSS
    TUT <-->|WebSocket| WSS
    STU <-->|HTTP| REST
    TUT <-->|HTTP| REST
    ADM <-->|HTTP| REST
    
    WSS --> QM
    REST --> QM
    REST --> SEC
    REST --> AN
    REST --> SM
    
    QM --> DB
    SEC --> DB
    AN --> DB
    SM --> DB
    WSS --> CACHE
```

### 4.3 Data Flow Diagram

```mermaid
graph TD
    S[Student] -->|Submit Query| P1[Queue Entry Process]
    P1 -->|Store| DS1[(Queue Data Store)]
    P1 -->|Broadcast| WS[WebSocket Service]
    
    T[Tutor] -->|View Queue| P2[Queue Management Process]
    DS1 -->|Retrieve| P2
    DS2[(Student History)] -->|Fetch| P2
    P2 -->|Display| T
    
    T -->|Resolve Query| P3[Resolution Process]
    P3 -->|Update| DS1
    P3 -->|Log| DS3[(Analytics Data Store)]
    P3 -->|Notify| WS
    
    A[Admin] -->|Request Reports| P4[Analytics Process]
    DS3 -->|Aggregate| P4
    P4 -->|Generate| REP[Reports]
    REP -->|Display| A
    
    WS -->|Updates| S
    WS -->|Updates| T
```

---

## 5. High-Level Design

### 5.1 Class Diagram

```mermaid
classDiagram
    class User {
        +int id
        +string username
        +string email
        +string role
        +authenticate()
        +hasPermission()
    }
    
    class Student {
        +int studentId
        +string name
        +joinQueue()
        +viewAssignment()
    }
    
    class Tutor {
        +int tutorId
        +string name
        +viewQueue()
        +resolveQuery()
        +accessHistory()
    }
    
    class QueueEntry {
        +int id
        +int studentId
        +int tutorId
        +string question
        +string seatNumber
        +string roomId
        +datetime timestamp
        +string status
        +assignTutor()
        +resolve()
    }
    
    class StudentHistory {
        +int id
        +int studentId
        +string queryText
        +datetime resolvedAt
        +int tutorId
        +getHistory()
    }
    
    class SeatingMap {
        +int id
        +string roomId
        +json layout
        +getStudentLocations()
        +updateLayout()
    }
    
    class Analytics {
        +int id
        +calculateMetrics()
        +identifyTrends()
        +generateReport()
    }
    
    class RBACMiddleware {
        +validateRole()
        +checkPermission()
        +enforceAccess()
    }
    
    User <|-- Student
    User <|-- Tutor
    Student "1" -- "*" QueueEntry
    Tutor "1" -- "*" QueueEntry
    Student "1" -- "*" StudentHistory
    QueueEntry "*" -- "1" SeatingMap
    StudentHistory "*" -- "1" Analytics
    RBACMiddleware -- User
```

### 5.2 ER Diagram

```mermaid
erDiagram
    USER ||--o{ QUEUE_ENTRY : submits
    USER ||--o{ STUDENT_HISTORY : has
    USER {
        int id PK
        string username
        string email
        string role
        string password_hash
    }
    
    QUEUE_ENTRY ||--|| TUTOR : "assigned to"
    QUEUE_ENTRY {
        int id PK
        int student_id FK
        int tutor_id FK
        string question
        string seat_number
        string room_id FK
        datetime timestamp
        string status
    }
    
    STUDENT_HISTORY {
        int id PK
        int student_id FK
        string query_text
        string resolution_notes
        datetime resolved_at
        int tutor_id FK
        int session_duration
    }
    
    ROOM ||--o{ QUEUE_ENTRY : contains
    ROOM ||--|| SEATING_MAP : has
    ROOM {
        string room_id PK
        string name
        int capacity
    }
    
    SEATING_MAP {
        int id PK
        string room_id FK
        json layout_data
        datetime updated_at
    }
    
    TUTOR ||--o{ STUDENT_HISTORY : resolves
    TUTOR {
        int tutor_id PK
        int user_id FK
        string specialisation
    }
    
    ANALYTICS_DATA {
        int id PK
        date report_date
        json metrics
        json trends
    }
```

---

## 6. Preliminary Schedule

| Task | Start Date | End Date | Dependencies | Owner |
|------|------------|----------|--------------|-------|
| Requirements Analysis & Design | 16/09/2025 | 30/09/2025 | None | Both |
| Django Channels Setup & WebSocket Testing | 01/10/2025 | 15/10/2025 | Requirements | Saud |
| RBAC Security Implementation | 16/10/2025 | 30/10/2025 | Channels Setup | Saud |
| Frontend UI Design (Bootstrap) | 01/11/2025 | 20/11/2025 | Requirements | Ashraful |
| Seating Map Development | 21/11/2025 | 10/12/2025 | Frontend UI | Ashraful |
| Backend Queue Logic & Database Schema | 11/12/2025 | 31/12/2025 | Security Implementation | Saud |
| Analytics Module Development | 01/01/2026 | 20/01/2026 | Database Schema | Saud |
| Frontend-Backend Integration | 21/01/2026 | 05/02/2026 | Both modules complete | Both |
| Live Lab Environment Testing | 06/02/2026 | 20/02/2026 | Integration | Both |
| Bug Fixes & Performance Optimisation | 21/02/2026 | 10/03/2026 | Testing | Both |
| Final Deployment & Documentation | 11/03/2026 | 25/03/2026 | Optimisation | Both |

---

## 7. Appendices

### 7.1 Technology Stack Summary
- **Backend Framework:** Django 4.2+ with Django Channels 4.0+
- **Real-Time:** WebSockets via Django Channels with Redis channel layer
- **Database:** PostgreSQL for production, SQLite for development
- **Frontend:** Bootstrap 5, Vanilla JavaScript, HTML5/CSS3
- **Security:** Django built-in auth, custom RBAC middleware
- **Testing:** Django TestCase, Selenium for UI testing, Postman for API
- **Deployment:** ASGI server (Daphne/Uvicorn), Nginx reverse proxy
- **Version Control:** GitLab with CI/CD pipeline

### 7.2 Key Enhancements from Year 3
1. **Real-Time Communication:** WebSocket integration for instant updates
2. **Security Layer:** RBAC preventing unauthorised access
3. **Visual Navigation:** Interactive seating maps
4. **Data Intelligence:** Performance analytics and student tracking
5. **Transparency:** Tutor assignment visibility
6. **Direct Resolution:** Tutors can resolve queries without student action
7. **Content Safety:** Profanity filtering on submissions

### 7.3 Success Metrics
- 95%+ reduction in time tutors spend locating students
- Sub-2-second queue update latency
- Zero unauthorised tutor dashboard access attempts succeed
- 90%+ positive user feedback from live lab testing
- Analytics identify 100% of students requesting help 5+ times weekly

### 7.4 References
- Django Channels Documentation: https://channels.readthedocs.io/
- Django Security Guide: https://docs.djangoproject.com/en/stable/topics/security/
- WebSocket Protocol RFC 6455: https://tools.ietf.org/html/rfc6455
- Bootstrap Documentation: https://getbootstrap.com/docs/
- PostgreSQL Performance Tuning: https://www.postgresql.org/docs/