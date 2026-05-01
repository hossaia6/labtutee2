# School of Computing &mdash; Year 4 Project Proposal Form

> Edit (then commit and push) this document to complete your proposal form.
> Make use of figures / diagrams where appropriate.
>
> Do not rename this file.

## SECTION A

|                     |                   |
|---------------------|-------------------|
|Project Title:       | Lab Tutee Queueing System |
|Student 1 Name:      | Ashraful Hossain  |
|Student 1 ID:        | 22444602          |
|Student 2 Name:      | Muhammad Saud Memon|
|Student 2 ID:        | 22379536          |
|Project Supervisor:  | John McKenna      |

> Ensure that the Supervisor formally agrees to supervise your project; this is only recognised once the
> Supervisor assigns herself/himself via the project Dashboard.
>
> Project proposals without an assigned
> Supervisor will not be accepted for presentation to the Approval Panel.

---

## SECTION B

> Guidance: This document is expected to be approximately 3 pages in length, but it can exceed this page limit.
> It is also permissible to carry forward content from this proposal to your later documents (e.g. functional
> specification) as appropriate.
>
> Your proposal must include *at least* the following sections.

### Introduction

The **Advanced Lab Tutee Queueing System** is an evolution of a previous year's project, designed to significantly enhance the efficiency, communication, and data-driven insights within university computer lab environments. The core purpose is to provide a seamless, real-time platform where students can request assistance from available tutors, and tutors can manage, prioritise, and resolve these requests efficiently. This iteration focuses heavily on improving **security**, **user experience**, and providing **performance analytics** to both tutors and the department. The system aims to replace traditional, often chaotic, hands-up or paper-based queueing methods with a modern, transparent, and trackable digital solution.

---

### Outline

The proposed project is a web-based, real-time application that manages the queue for student assistance in a lab setting. The system will feature two primary interfaces: a **Student Dashboard** and a **Tutor Dashboard**. Students can submit queries, view their position in the queue, and see which tutor is assigned to them. Tutors, through a secure dashboard, will manage the dynamic queue, view detailed student seating maps to locate students efficiently, track student help history, and log resolutions. The system will be built upon the **Django framework**, utilising **Django Channels/WebSockets** for instant updates, and feature robust **access control** to ensure security and data integrity. Live testing in actual lab environments is a key part of the project plan to ensure practical robustness and performance under real-world load.

---

### Background

The project originates from the acknowledged need to streamline the process of students seeking help and tutors providing assistance in large lab environments. The previous system provided a basic digital queue. This Advanced Lab Tutee Queueing System addresses the recognised shortcomings of the predecessor, specifically: lack of tutor-student assignment transparency, limited security (especially regarding unauthorised access to tutor functions), poor mechanisms for identifying students needing extra help, and the absence of tools to efficiently locate students within a lab. The ideas for **tutor assignment visibility**, **seating map integration**, and **enhanced security/analytics** stem directly from feedback and identified areas for substantial operational improvement within the School of Computing.

---

### Achievements

The project will deliver the following key functions and features:

* **Tutor Assignment Visibility:** Students will see the name of the tutor currently attending to their request, increasing transparency.
* **Dynamic Queue System:** A robust system for students to submit questions and for tutors to manage, prioritise, and resolve them from a centralised dashboard. Tutors can resolve a query without requiring further student-side action.
* **Enhanced Security and Authentication:** Redesigned login and registration with improved security, and robust **Role-Based Access Control** to prevent unauthorised access (e.g., via direct URL manipulation) to tutor dashboards.
* **Lab Seating Map Integration:** Visual seating layouts of different labs will be displayed on the Tutor Dashboard to help tutors locate students quickly and efficiently.
* **Performance Analytics & History:** Tutors and staff can view statistics and history tracking of student requests, which is crucial for identifying students requiring additional academic support and general lab assistance trends.
* **Content Filtering:** Implementation of filters to prevent the use of inappropriate names or text in queue entries, maintaining professionalism.
* **Room Identification:** Clear display of the current lab room number on student dashboards.

The primary users will be **Students** (submitting queries and viewing queue status) and **Tutors/Staff** (managing the queue, viewing analytics, and providing assistance).

---

### Justification

The Lab Tutee Queueing System will be extremely useful for the School of Computing by:

* **Improving Efficiency (How/Why):** It streamlines the help-seeking process, significantly reducing the time students wait for assistance and the time tutors spend locating them, thus maximising productive lab time.
* **Enhancing Transparency and Experience (Why/How):** Real-time updates, especially tutor assignment visibility, provide students with a better, less frustrating user experience.
* **Providing Data-Driven Insights (Why/When):** The performance analytics and history tracking will allow staff to identify students struggling academically early in the semester (**When**) and to assess the most common help topics and tutor load.
* **Strengthening Security (Why/Where):** The robust access control will safeguard sensitive departmental tools and student data (**Where**) by preventing unauthorised access to the tutor interface.
* **Ensuring Reliability (When/Where):** The plan to conduct **live testing** within actual lab environments (**Where**) ensures the system is reliable and scalable for departmental use during periods of heavy load (**When**).

---

### Programming language(s)

* **Backend:** Python (Django Framework)
* **Frontend:** JavaScript, HTML, CSS
* **Database Query Language:** SQL

---

### Programming tools / Tech stack

* **Web Framework (Backend):** Django
* **Real-time Communication:** Django Channels (utilising WebSockets)
* **Frontend Library/Framework:** Bootstrap CSS (for responsive design and UI components)
* **Version Control:** GitLab
* **API Testing:** Postman
* **Code Editor/IDE:** Visual Studio Code
* **Database Management:** PostgreSQL / SQLite
* **Data Management/Admin:** Django Admin

---

### Hardware

* **Standard Platforms:** PC/Laptop (Windows / Linux), Mobile Devices (Android / iOS) for basic access.
* **Special Requirements:**
    * Large Display Monitors or Projectors in labs for tutors to view the queue and seating maps clearly.
    * Stable Network Access (Wi-Fi/Ethernet) in all designated labs to enable the real-time updates via WebSockets.
    * Touchscreen Devices or Tablets (Optional) for tutors to interact with the dashboard conveniently while moving around the lab.

---

### Learning Challenges

The main new things and technical challenges to be overcome include:

1.  **Real-Time Updates & Scalability:** Mastering **Django Channels** and **WebSockets** to ensure the queue, seating map, and tutor assignments update seamlessly and instantly across all connected users (students and tutors) without performance degradation under heavy load.
2.  **Advanced Security Controls:** Implementing robust **Role-Based Access Control (RBAC)** and secure session management to specifically prevent unauthorised access to tutor dashboards, especially via methods like URL manipulation or session hijacking.
3.  **Data Visualisation and Analytics:** Developing effective methods within the Django ecosystem to process, aggregate, and present meaningful statistics on student query types, frequency of help-seeking, and tutor performance in an easily digestible format.
4.  **UI/UX Testing:** Successfully planning and conducting **usability testing** in *actual lab environments* to gather practical feedback and iterate on the design to ensure the system is genuinely intuitive and efficient for both students and tutors.

---

### Breakdown of work

The project is divided to ensure clear separation of responsibilities between the two students, with each managing core parts of the system and ensuring comprehensive coverage of all stated goals.

#### Ashraful Hossain:

* **Frontend Development (HTML, CSS, JavaScript, Bootstrap):** Responsible for designing and implementing the entire user interface for both the Student and Tutor Dashboards, focusing on modern design principles, responsiveness, and usability (UI/UX).
* **Seating Map Implementation:** Developing the visual lab seating map layouts, integrating them into the Tutor Dashboard, and linking the real-time student presence/queue status to the map display.
* **Enhanced Registration and User Interface Improvements:** Implementing the front-end logic and design for the secure and improved registration and login mechanisms.
* **Frontend Real-Time Integration:** Integrating the real-time data from the backend (Django Channels) to update the queue, seating map, and tutor assignments on the client side.

#### Muhammad Saud Memon:

* **Backend Development (Python, Django):** Core logic for queue management, request handling, tutor assignment algorithms, and system architecture.
* **Database Design and Integration (PostgreSQL / SQLite):** Designing the schema for managing student data, tutor accounts, session data, queue history, and performance statistics.
* **Tutor Dashboard Enhancements & Analytics:** Building the backend logic for all tutor-specific features, including data processing for student statistics, history tracking, and the ability for tutors to resolve queries directly from their dashboard.
* **Real-Time Communication (Django Channels):** Implementation and management of the WebSockets architecture for instant, bi-directional communication between client and server.
* **Access Control and Security:** Developing the **Role-Based Access Control** (RBAC) system to ensure secure authentication, prevent unauthorised access to the tutor dashboard via direct URL manipulation, and implement content filtering logic.

---

### Risk Register

You are to complete a risk register to demonstrate how you will account for the potential risks (i.e. something going wrong) when youa re working on your proiject.
The purpose of a risk register is to identify potential issues beforehand and plan mitigation strategies to ensure the success of the project.
The reisks are different for each project by some examples include

if you are using physical components (e..g sensors), what happens if they never arrive, or if they break, or if they are not suitable?
if you are creating an AI/ML method , what happens if there is no suitable training data, or if the model performs poorly after training?

| Description | Likelyhood | Severity | Mitigation |
|-------------|------------|----------|------------|
| **Real-Time Performance Degradation** (System slows/fails under high student load due to heavy use of WebSockets/Channels). | Medium | High | Rigorous load testing and profiling of Django Channels/WebSocket connections. Implementing efficient asynchronous tasks and database queries to minimise latency. |
| **Unauthorised Access to Tutor Dashboard** (Security breach via session manipulation or direct URL access). | Medium | High | Implement strict **Role-Based Access Control (RBAC)** in the backend. Use Django's built-in security features, session validation checks on every sensitive endpoint, and two-factor authentication for tutors. |
| **Complexity of Seating Map Implementation** (Difficulty in accurately representing various lab layouts and linking real-time data). | Medium | Medium | Start with a simple, standard layout model and use SVG or similar flexible vector graphics for easy scaling and modification. Prioritise a working, functional map over complex visual aesthetics initially. |
| **Lack of Usability in Lab Environment** (System proves inefficient or complex for actual students/tutors to use). | Medium | Medium | Integrate **UI/UX testing** sessions early in development, conducting live testing in a *real lab setting* with a small group of users to gather practical feedback and iterate on the interface design. |
| **Failure to Deploy/Configure Channels Correctly** (Issues with setting up the ASGI server, channel layers, or deployment environment). | Low | High | Use established, well-documented hosting platforms (e.g., Heroku or a similar PaaS) with clear Django Channels deployment guides. Focus on a minimal viable Channels implementation early in the project. |

#### Student 1 (Ashraful Hossain)

My primary risks relate to the **Frontend and UI/UX implementation**:

* **Risk:** The responsive design fails across multiple device types/screen sizes, particularly on mobile devices used by tutors.
* **Mitigation:** I will strictly adhere to Bootstrap's mobile-first principles and utilise browser development tools for thorough cross-browser and mobile device emulation testing throughout the development phase.
* **Risk:** The seating map implementation is visually complex and hard to update or maintain for different lab room configurations.
* **Mitigation:** I will design the seating map structure using a modular, data-driven approach (e.g., using a JSON configuration for seat locations) rather than hard-coding, allowing for easy map switching and maintenance.

#### Student 2 (Muhammad Saud Memon)

My primary risks relate to the **Backend, Real-Time Systems, and Security**:

* **Risk:** Django Channels configuration for WebSockets is unstable, leading to unreliable real-time updates and frequent connection drops.
* **Mitigation:** I will dedicate a significant amount of time to learning and implementing the official Django Channels documentation, starting with simple examples to ensure a stable foundation for the channel layers and consumer logic before integrating complex features.
* **Risk:** The security and access control mechanism (RBAC) is flawed, allowing non-tutors to access the dashboard.
* **Mitigation:** I will implement a robust middleware or decorator for all tutor-facing views, strictly checking user roles and session integrity. Postman will be used for negative testing (i.e., attempting to access with a non-tutor account) to verify security layers.

## Example

> Example: Here's how you can include images in markdown documents...

<p align="center">
  <img src="./res/cat.png" width="300px">
</p>