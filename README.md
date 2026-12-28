# Medical Laboratory Management System (LaboratoryX)

A modular medical laboratory management system developed on **Odoo 19** (`odoo:19.0`), **Python**, and **PostgreSQL** (`postgres:16`), orchestrated using **Docker Compose**.

The project addresses a real-world business need: replacing the manual, fragmented processes of a medical analysis laboratory with a centralized ERP platform. In this system, every user—from the receptionist to the medical director—has their own dedicated workspace, specific access rights, and tailored workflows.

## Challenges Addressed
- **Operational Fragmentation:** Centralizes patient reception, sample collection, analysis execution, clinical validation, billing, and inventory management into a single system.
- **Medical Traceability:** Ensures end-to-end tracking of every sample and analysis request, with a clear separation of responsibilities.
- **Cost and Equipment Control:** Links reagent consumption and the preventive/corrective maintenance of laboratory instruments with accounting.
- **Reproducible Deployment:** A fully containerized environment using Docker (`laborax_odoo19` and `laborax_postgres`).

---

## Custom Module Architecture (`extra-addons/`)

Each module corresponds to a specific function within the laboratory and interacts with the others within the `LaboratoryX` framework:

### 1. `laborax_receptionist` — Reception & Patient Management
The entry point of the workflow.
- Registration and management of patient records (personal information, history).
- Creation of analysis requests and medical prescriptions.
- Appointment scheduling and routing to the sample collection area.
- Tracking of case progress to provide updates to patients and deliver validated results. ### 2. `laborax_sample_collection` — Sample Collection & Traceability
Acts as the link between reception and the technical laboratory area.
- Receiving collection requests originating from the front desk.
- Unique identification of samples (labeling/tracking codes) and linking them to the patient and requested tests.
- Managing sample statuses (pending, collected, rejected/non-compliant, sent to the laboratory).
- Tracking the receipt of specimen tubes by the technical laboratory team.

### 3. `laborax_laboratory_technician` — Execution of Technical Analyses
The operational core of the laboratory.
- Accessing the work queue for samples ready for analysis.
- Entering analysis results and technical parameters.
- Performing first-level quality control and flagging critical values ​​or anomalies.
- Submitting results for final medical validation.

### 4. `laborax_laboratory_director` — Management & Medical Validation
The layer for supervision and clinical accountability.
- Reviewing and providing biological validation for results entered by technicians.
- Authorizing the release and delivery of laboratory reports.
- Overseeing overall laboratory activity (test volumes, turnaround times, compliance).
- Utilizing management dashboards to support decision-making.

### 5. `laborax_stock_manager` — Inventory & Consumables Management
Ensures the continuity of laboratory testing.
- Monitoring stock levels of reagents, diagnostic kits, specimen tubes, and medical consumables.
- Managing inventory intake/outflow and setting alerts for minimum stock thresholds or expiration dates.
- Coordinating supplier orders and procurement.

### 6. `laborax_maintenance` — Equipment Maintenance
Ensures the reliability of laboratory hardware and automated instruments.
- Maintaining an inventory of laboratory devices and equipment. - Scheduling of preventive maintenance and tracking of corrective interventions (breakdowns).
- Maintenance history and machine availability status.

### 7. `laborax_accountant` — Accounting & Invoicing
Manages the financial side of the laboratory.
- Invoicing for analyses and tracking of payments from patients/organizations.
- Expense tracking (reagent purchases, maintenance, overheads).
- Financial monitoring and accounting reporting integrated into the operational workflow.

### 8. `laborax_system_administrator` — System Administration & Security
Ensures proper technical functioning and governance.
- Management of users, roles, and access rights (strict compartmentalization by job function).
- Global platform configuration and oversight of installed modules.
- Technical maintenance, logs, and configuration management.

---

## Technical Stack
- **ERP / Framework:** Odoo 19 (`odoo:19.0`)
- **Language:** Python, XML, QWeb
- **Database:** PostgreSQL (`postgres:16`)
- **Containerization:** Docker / Docker Compose

## Local Installation and Launch
1. Clone the repository:
```bash
git clone [https://github.com/anas-dev04/Medical-laboratory-management-system.git](https://github.com/anas-dev04/Medical-laboratory-management-system.git)
cd Medical-laboratory-management-system
