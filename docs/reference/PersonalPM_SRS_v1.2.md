# Engineering Project Management & Control System (EPMCS)

## Software Requirements Specification (SRS)

**Document ID:** EPMCS-SRS-001\
**Version:** 1.2\
**Status:** Baseline draft for development\
**Date:** 9 December 2026\
**Application type:** Personal, local-first engineering project
management application, including tracking of personal AI-assisted
projects\
**Initial platform:** Python desktop/local web application using
Streamlit\
**Deployment target:** Windows PC

------------------------------------------------------------------------

## Document control

  -----------------------------------------------------------------------
  Field                               Value
  ----------------------------------- -----------------------------------
  System name                         Engineering Project Management &
                                      Control System (EPMCS)

  Document title                      Software Requirements Specification

  Document number                     EPMCS-SRS-001

  Version                             1.2

  Status                              Baseline draft

  Prepared for                        Personal engineering and
                                      AI-assisted project management use

  Primary user                        Project Engineer / Project Manager

  Initial deployment                  Local Windows computer

  Data sensitivity                    Project data may include
                                      confidential engineering and
                                      commercial information
  -----------------------------------------------------------------------

### Revision history

  Version   Date         Description
  --------- ------------ --------------------------
  1.0       09-12-2026   Initial consolidated SRS
  1.1       09-12-2026   Personal/AI project track
  1.2       09-12-2026   Phase 1 = personal tracker

------------------------------------------------------------------------

# 1. Introduction

## 1.1 Purpose

This Software Requirements Specification (SRS) defines the functional,
technical, operational, data, interface, security, and performance
requirements for the Engineering Project Management & Control System
(EPMCS).

EPMCS is intended to provide one integrated application for planning,
executing, monitoring, and closing engineering and industrial projects.
It will consolidate project information that would otherwise be
distributed across spreadsheets, documents, emails, and separate
tracking tools.

In addition, EPMCS shall serve as the user's tracker for personal
projects developed with Claude and other AI tools. These projects are
typically smaller, run by one person, and spread across AI
conversations, code repositories, prompts, and local folders. EPMCS
shall bring them into the same application through a lightweight
**Personal project track** (Section 4.19), without forcing the
engineering project-controls modules onto them.

This document is the baseline reference for software architecture,
database design, implementation, testing, and future enhancement.

## 1.2 Product vision

EPMCS shall operate as a personal project controls office. It shall help
the user:

-   Manage multiple projects through their full lifecycle.
-   Control project scope, schedule, cost, resources, and progress.
-   Manage engineering deliverables and document revisions.
-   Track procurement packages, vendors, purchase orders, and
    deliveries.
-   Monitor construction, quality, HSE, testing, commissioning, and
    handover.
-   Maintain risks, issues, changes, actions, decisions, and meeting
    records.
-   Generate consistent dashboards and project reports.
-   Reuse project templates and registers across different project
    types.
-   Track personal projects built with Claude and other AI tools,
    including AI work sessions, prompts, outputs, decisions, lessons,
    and AI spend.

The system shall be industry-independent at its core, with configurable
disciplines, project phases, document types, workflows, and templates.

## 1.3 Intended project types

The initial design shall support, but not be limited to:

-   Power plants and industrial facilities.
-   Air-cooled condensers (ACC).
-   Electrical substations and power transmission.
-   Renewable energy and energy infrastructure.
-   Electrical, instrumentation, and control projects.
-   HVAC and MEP projects.
-   Industrial automation and process engineering.
-   Engineering consultancy and technical project management.
-   Personal and side projects developed with AI tools, such as
    software, automation, data analysis, writing, research, and
    learning projects.

## 1.4 Intended users

The initial release is intended for one primary user acting in different
project roles:

-   Project Manager.
-   Project Engineer.
-   Engineering Manager.
-   Project Controls Engineer.
-   Document Controller.
-   Procurement Coordinator.
-   Construction / Commissioning Coordinator.
-   Individual maker managing personal projects built with Claude and
    other AI tools.

The architecture should not prevent future support for multiple users
and role-based permissions.

## 1.5 Definitions and abbreviations

  Term   Definition
  ------ -------------------------------------------
  AC     Actual Cost
  API    Application Programming Interface
  BAC    Budget at Completion
  CAPA   Corrective and Preventive Action
  CBS    Cost Breakdown Structure
  CPI    Cost Performance Index
  CPM    Critical Path Method
  EAC    Estimate at Completion
  EDR    Engineering Deliverables Register
  EPC    Engineering, Procurement and Construction
  ETC    Estimate to Complete
  EV     Earned Value
  EVM    Earned Value Management
  FAT    Factory Acceptance Test
  HSE    Health, Safety and Environment
  ITP    Inspection and Test Plan
  KPI    Key Performance Indicator
  LLM    Large Language Model
  MCP    Model Context Protocol
  NCR    Non-Conformance Report
  PO     Purchase Order
  PEP    Project Execution Plan
  PTW    Permit to Work
  PV     Planned Value
  RFQ    Request for Quotation
  SRS    Software Requirements Specification
  SPI    Schedule Performance Index
  TBE    Technical Bid Evaluation
  TQ     Technical Query
  WBS    Work Breakdown Structure

## 1.6 Reference principles

The application shall use established project-controls practices as
guidance. It is not intended to certify contractual, financial,
engineering, or safety compliance automatically. Project-specific
procedures and applicable standards remain authoritative.

------------------------------------------------------------------------

# 2. Scope

## 2.1 In scope

The system shall provide the following capabilities:

1.  Project setup and administration.
2.  Scope, WBS, and project configuration.
3.  Planning, scheduling, milestones, and progress.
4.  Engineering management and deliverables control.
5.  Document control and revision history.
6.  Procurement and vendor management.
7.  Cost and commercial controls.
8.  Resource and manpower tracking.
9.  Construction and site execution tracking.
10. Testing, commissioning, and handover.
11. Quality management.
12. HSE tracking.
13. Risk and issue management.
14. Change management.
15. Meetings, communication, actions, and decisions.
16. Dashboards, analytics, and reporting.
17. Data import, export, backup, and restore.
18. Personal and AI-assisted project tracking.

## 2.2 Out of scope for the initial release

The following are explicitly excluded from the initial release:

-   Full ERP and accounting functionality.
-   Statutory invoicing and tax filing.
-   Real-time SCADA or plant control.
-   CAD authoring or modification.
-   Full replacement of Primavera P6 or Microsoft Project.
-   Multi-company cloud collaboration.
-   Automated contractual or legal decisions.
-   Automated engineering design approval.
-   Autonomous safety decisions.
-   Automatic capture of conversations or usage data from AI tools
    (manual entry, file import, and the AI update inbox only in the
    initial release).
-   Storage of AI-tool API keys, passwords, or access tokens.
-   Running AI models from within EPMCS.

These may be considered as future integrations or extensions.

## 2.3 Product releases

Each release shall be usable on its own. Phase 1 delivers a personal
project tracker that the user can start using immediately; later
releases add engineering capability step by step on the same database
(see Section 14.3).

  -----------------------------------------------------------------------
  Release                             Scope
  ----------------------------------- -----------------------------------
  v0.1 Personal Tracker (Phase 1)     Usable daily for personal hobby and
                                      AI projects: Personal project
                                      track, project register, action
                                      board, AI tool register, AI session
                                      log, links, outputs, decisions,
                                      lessons, AI update inbox for
                                      /epmcs-update, portfolio board,
                                      stale-project flag, CSV/Excel
                                      export, manual backup and restore.

  v0.2 Personal Plus and engineering  Prompt library, AI spend,
  foundation                          milestones, weekly personal review,
                                      in-app alerts, automatic backup.
                                      Engineering track project setup,
                                      phases and disciplines, WBS,
                                      document register and revisions,
                                      Excel import.

  v0.3 Planning and engineering       Activities, schedule baseline,
                                      Gantt, CPM, engineering
                                      deliverables register, progress
                                      measurement.

  v0.4 Procurement                    Vendors, packages, RFQ/PO tracking,
                                      vendor documents, deliveries.

  v0.5 Cost, risk and change          Budget, commitments, transactions,
                                      EAC, EVM, risk, issue and change
                                      management.

  v0.6 Execution and compliance       Construction, quality, HSE,
                                      commissioning, handover.

  v0.7 Dashboards and reports         Executive dashboard, personal
                                      cockpit, module dashboards,
                                      daily/weekly/monthly reports in
                                      Excel, PDF and Word, reporting
                                      snapshots.

  v1.0 Release                        Validation, hardening,
                                      documentation, packaging.

  Future                              Multi-user support, EPMCS MCP
                                      server, integrations, AI assistant,
                                      predictive analytics.
  -----------------------------------------------------------------------

------------------------------------------------------------------------

# 3. Overall system description

## 3.1 Product perspective

EPMCS shall be a modular local-first application. The initial user
interface shall be implemented using Streamlit. Business logic shall be
separated from presentation logic and database access.

The application shall use a relational database and a controlled
project-file storage structure. Dashboard values shall be derived from
validated project records and saved reporting snapshots where historical
reporting is required.

## 3.2 High-level architecture

``` mermaid
flowchart TB
    USER[User] --> UI[Streamlit User Interface]
    UI --> APP[Application and Service Layer]

    APP --> PROJECT[Project Management]
    APP --> PLAN[Planning and Scheduling]
    APP --> ENG[Engineering Management]
    APP --> PROC[Procurement]
    APP --> COST[Cost Control]
    APP --> EXEC[Construction and Commissioning]
    APP --> QHSE[Quality and HSE]
    APP --> RISK[Risk, Issue and Change]
    APP --> DOC[Document Control]

    PROJECT --> DB[(SQLite Database)]
    PLAN --> DB
    ENG --> DB
    PROC --> DB
    COST --> DB
    EXEC --> DB
    QHSE --> DB
    RISK --> DB
    DOC --> DB

    APP --> CALC[Calculation Services]
    APP --> REPORT[Reporting Services]
    APP --> STORAGE[Project File Storage]
    DB --> DASH[Dashboard and Analytics]
    REPORT --> OUTPUT[Excel, PDF and Word]
```

## 3.3 Architectural principles

-   Modular monolith for the initial release.
-   Clear separation of UI, services, repositories, models, and
    calculations.
-   Relational database with referential integrity.
-   Project-level data ownership and filtering.
-   Configurable workflows and templates.
-   Auditability of important changes.
-   Local-first operation without internet dependency.
-   Future migration path to PostgreSQL and a different frontend.
-   No confidential project data committed to the source-code
    repository.

## 3.4 Operating environment

  -----------------------------------------------------------------------
  Item                                Initial requirement
  ----------------------------------- -----------------------------------
  Operating system                    Windows 10/11

  Runtime                             Supported Python 3 version,
                                      preferably Python 3.12 or later

  Interface                           Local browser interface served by
                                      Streamlit

  Database                            SQLite

  Storage                             Local disk

  Internet                            Not required for normal operation

  Display                             Responsive desktop layout; usable
                                      on tablet where practical

  Source control                      Git and GitHub for source code only
  -----------------------------------------------------------------------

## 3.5 User workflow

Typical project creation workflow:

1.  Launch EPMCS.
2.  Create a new project.
3.  Enter project identity and contract information.
4.  Select project type and template.
5.  Configure disciplines and project phases.
6.  Create or import WBS.
7.  Configure document and register templates.
8.  Create or import initial schedule.
9.  Enter budget and baseline information.
10. Activate the project.
11. Open the project dashboard.

Typical daily workflow:

1.  Review project alerts and management-attention items.
2.  Review tasks, actions, and upcoming deadlines.
3.  Update engineering deliverables.
4.  Update procurement and vendor status.
5.  Update activity progress and forecast dates.
6.  Update cost transactions and forecasts as applicable.
7.  Review risks, issues, changes, and quality items.
8.  Save a reporting snapshot at the required cut-off.
9.  Generate the required project report.

Typical personal AI-project workflow:

1.  Create a project on the Personal track and record the goal,
    definition of done, category, and data classification.
2.  Select the AI tools used on the project (for example Claude,
    Claude Code, ChatGPT, GitHub Copilot, Cursor).
3.  Add links to the relevant AI conversations or Claude Projects,
    repositories, and local folders.
4.  Create backlog items and set the next action.
5.  At the end of each working session, run the `/epmcs-update`
    Claude command. It writes an AI update file to the EPMCS inbox,
    and EPMCS imports the session, actions, outputs, decisions, and
    lessons. The user confirms any proposed status change. Manual
    entry remains available for tools without the command.
6.  Register outputs produced and record whether they were reviewed or
    tested.
7.  Record decisions and lessons learned as they arise.
8.  Review the personal portfolio board weekly: stale projects, next
    actions, AI spend.
9.  Close the project against its definition of done, or mark it
    Paused or Abandoned with a reason.

------------------------------------------------------------------------

# 4. Functional requirements

Priority definitions:

-   **Must:** Required for the defined release or essential system
    integrity.
-   **Should:** Important, but may be scheduled after Phase 1.
-   **Could:** Desirable enhancement.
-   **Later:** Explicitly deferred.

## 4.1 Project setup and administration

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  PRJ-001                 The system shall allow  Must
                          creation, editing,      
                          archiving, and          
                          reopening of projects.  

  PRJ-002                 Each project shall have Must
                          a unique project ID.    

  PRJ-003                 The system shall store  Must
                          project name, client,   
                          location, project       
                          manager, description,   
                          and status.             

  PRJ-004                 The system shall store  Must
                          planned start and       
                          finish dates.           

  PRJ-005                 The system shall        Should
                          support                 
                          project-specific        
                          currency, units, and    
                          working calendars.      

  PRJ-006                 The system shall        Must
                          support configurable    
                          project phases and      
                          disciplines.            

  PRJ-007                 The system shall        Should
                          support project         
                          templates.              

  PRJ-008                 The system shall allow  Should
                          project-level           
                          configuration of        
                          registers and           
                          workflows.              

  PRJ-009                 Records displayed       Must
                          within a project shall  
                          be filtered by the      
                          selected project.       

  PRJ-010                 The system shall        Must
                          preserve archived       
                          project data.           
  -----------------------------------------------------------------------

## 4.2 WBS and scope management

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  WBS-001                 The system shall create Must
                          hierarchical WBS        
                          elements.               

  WBS-002                 Each WBS element shall  Must
                          have a unique code      
                          within its project.     

  WBS-003                 WBS elements shall      Must
                          support parent-child    
                          relationships.          

  WBS-004                 Activities,             Must
                          deliverables, and cost  
                          items shall be linkable 
                          to WBS elements.        

  WBS-005                 The system shall        Should
                          support WBS import and  
                          export through          
                          Excel/CSV.              

  WBS-006                 Changes to an approved  Should
                          scope baseline shall be 
                          traceable to a change   
                          request.                
  -----------------------------------------------------------------------

## 4.3 Planning and scheduling

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  SCH-001                 The system shall        Must
                          create, edit, archive,  
                          and search schedule     
                          activities.             

  SCH-002                 Each activity shall     Must
                          have a unique activity  
                          ID within its project.  

  SCH-003                 Activities shall be     Must
                          linkable to WBS         
                          elements.               

  SCH-004                 Activities shall        Must
                          support planned start   
                          and finish dates.       

  SCH-005                 Activities shall        Must
                          support actual start    
                          and finish dates.       

  SCH-006                 Activities shall        Must
                          support duration,       
                          progress, status,       
                          owner, and priority.    

  SCH-007                 The system shall        Should
                          support predecessor and 
                          successor               
                          relationships.          

  SCH-008                 The system shall        Should
                          support                 
                          finish-to-start,        
                          start-to-start,         
                          finish-to-finish, and   
                          start-to-finish         
                          dependencies.           

  SCH-009                 The system shall        Must
                          support milestones.     

  SCH-010                 The system shall        Should
                          support approved        
                          schedule baselines.     

  SCH-011                 The system shall        Should
                          display a Gantt chart.  

  SCH-012                 The system shall        Should
                          calculate early dates,  
                          late dates, total       
                          float, and critical     
                          path.                   

  SCH-013                 The system shall        Must
                          identify overdue and    
                          forecast-late           
                          activities.             

  SCH-014                 The system shall        Should
                          provide configurable    
                          look-ahead periods.     

  SCH-015                 The system should       Later
                          support Microsoft       
                          Project schedule        
                          import/export.          

  SCH-016                 Schedule calculations   Must
                          shall detect dependency 
                          cycles and invalid date 
                          logic.                  
  -----------------------------------------------------------------------

## 4.4 Engineering management

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  ENG-001                 The system shall        Must
                          maintain an Engineering 
                          Deliverables Register   
                          (EDR).                  

  ENG-002                 Deliverables shall      Must
                          include document        
                          number, title,          
                          discipline, type,       
                          owner, WBS, and status. 

  ENG-003                 Deliverables shall      Must
                          include planned and     
                          actual submission       
                          dates.                  

  ENG-004                 Deliverables shall      Must
                          support revision        
                          history.                

  ENG-005                 Deliverables shall      Must
                          support internal review 
                          and client review       
                          statuses.               

  ENG-006                 The system shall track  Must
                          client approval status  
                          and comments.           

  ENG-007                 The system shall        Should
                          maintain a Technical    
                          Query Register.         

  ENG-008                 The system shall        Should
                          maintain drawing,       
                          calculation,            
                          specification, and      
                          interface registers.    

  ENG-009                 The system shall        Must
                          support                 
                          discipline-based        
                          filtering and           
                          reporting.              

  ENG-010                 The system shall link   Should
                          engineering             
                          deliverables to         
                          schedule activities and 
                          procurement packages.   

  ENG-011                 The system shall        Should
                          calculate engineering   
                          progress using          
                          configurable stage      
                          weights.                

  ENG-012                 The system shall        Must
                          identify overdue        
                          submissions and pending 
                          reviews.                

  ENG-013                 The system shall retain Must
                          superseded document     
                          revisions.              
  -----------------------------------------------------------------------

## 4.5 Document control

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  DOC-001                 The system shall        Must
                          maintain a searchable   
                          document index.         

  DOC-002                 Documents shall have    Must
                          unique project document 
                          numbers.                

  DOC-003                 The system shall record Must
                          document title, type,   
                          discipline, revision,   
                          status, and owner.      

  DOC-004                 The system shall store  Must
                          a file path or managed  
                          attachment reference.   

  DOC-005                 The system shall        Must
                          support document        
                          revision history.       

  DOC-006                 The system shall record Should
                          issue and transmittal   
                          information.            

  DOC-007                 The system shall        Should
                          support document        
                          classification and      
                          tags.                   

  DOC-008                 The system shall detect Should
                          likely duplicate        
                          document numbers and    
                          file references.        

  DOC-009                 The system shall not    Must
                          silently overwrite an   
                          existing revision or    
                          file.                   

  DOC-010                 The system shall report Must
                          missing or unavailable  
                          linked files.           
  -----------------------------------------------------------------------

## 4.6 Procurement and vendor management

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  PRC-001                 The system shall        Must
                          maintain a vendor       
                          register.               

  PRC-002                 The system shall        Must
                          maintain procurement    
                          packages.               

  PRC-003                 Packages shall support  Should
                          RFQ, quotation, TBE,    
                          CBE, PO, manufacturing, 
                          inspection, and         
                          delivery stages.        

  PRC-004                 The system shall track  Should
                          purchase order value    
                          and dates.              

  PRC-005                 The system shall track  Should
                          vendor document         
                          submissions and         
                          reviews.                

  PRC-006                 The system shall track  Must
                          required, forecast, and 
                          actual delivery dates.  

  PRC-007                 The system shall flag   Must
                          forecast-late and       
                          overdue deliveries.     

  PRC-008                 Procurement packages    Should
                          shall be linkable to    
                          WBS, schedule, budget,  
                          equipment, and          
                          engineering             
                          deliverables.           

  PRC-009                 The system shall        Could
                          support vendor          
                          performance notes and   
                          evaluations.            
  -----------------------------------------------------------------------

## 4.7 Cost and commercial control

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  CST-001                 The system shall store  Must
                          the original approved   
                          project budget.         

  CST-002                 The system shall store  Must
                          approved budget changes 
                          separately.             

  CST-003                 The system shall        Must
                          calculate the current   
                          approved budget.        

  CST-004                 The system shall record Must
                          actual cost             
                          transactions.           

  CST-005                 The system shall        Must
                          maintain commitments    
                          separately from actual  
                          expenditure.            

  CST-006                 The system shall        Should
                          support forecast cost   
                          and Estimate at         
                          Completion (EAC).       

  CST-007                 The system shall        Should
                          support cost breakdown  
                          by WBS and cost code.   

  CST-008                 The system shall        Could
                          support cash-flow       
                          forecasting.            

  CST-009                 The system shall        Should
                          support change-order    
                          cost impacts.           

  CST-010                 The system shall        Should
                          calculate EV, PV, AC,   
                          CV, SV, CPI, and SPI    
                          where the required      
                          inputs exist.           

  CST-011                 The system shall        Must
                          prevent duplicate       
                          recognition of the same 
                          cost as both commitment 
                          and actual cost.        

  CST-012                 The system shall retain Should
                          the currency and        
                          exchange-rate           
                          assumptions used in     
                          reports.                
  -----------------------------------------------------------------------

## 4.8 Resource and manpower management

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  RES-001                 The system shall        Should
                          maintain a resource     
                          register.               

  RES-002                 Resources shall support Should
                          discipline, role,       
                          skills, and             
                          availability.           

  RES-003                 Resources shall be      Should
                          assignable to           
                          activities.             

  RES-004                 The system shall        Should
                          compare planned and     
                          actual manpower where   
                          data is entered.        

  RES-005                 The system shall        Could
                          identify resource       
                          over-allocation where   
                          allocation data is      
                          available.              
  -----------------------------------------------------------------------

## 4.9 Construction and site execution

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  CON-001                 The system shall        Should
                          maintain site activity  
                          and installation        
                          records.                

  CON-002                 The system shall record Should
                          daily and weekly site   
                          reports.                

  CON-003                 The system shall track  Could
                          site manpower and       
                          equipment utilization.  

  CON-004                 The system shall track  Should
                          material receipt and    
                          installation status.    

  CON-005                 The system shall        Should
                          maintain site           
                          instructions and        
                          construction queries.   

  CON-006                 The system shall        Should
                          support redline and     
                          as-built drawing        
                          references.             

  CON-007                 Construction progress   Should
                          shall be linkable to    
                          schedule activities and 
                          equipment.              
  -----------------------------------------------------------------------

## 4.10 Testing, commissioning, and handover

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  COM-001                 The system shall        Should
                          maintain commissioning  
                          systems and equipment   
                          records.                

  COM-002                 The system shall track  Should
                          pre-commissioning and   
                          commissioning           
                          checklists.             

  COM-003                 The system shall track  Should
                          FAT and SAT status and  
                          reports.                

  COM-004                 The system shall record Should
                          test procedures,        
                          results, dates, and     
                          responsible persons.    

  COM-005                 The system shall        Should
                          maintain punch items    
                          and closure evidence.   

  COM-006                 The system shall track  Should
                          system completion and   
                          handover certificates.  

  COM-007                 The system shall        Should
                          identify outstanding    
                          items preventing        
                          handover.               
  -----------------------------------------------------------------------

## 4.11 Quality management

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  QUA-001                 The system shall        Should
                          maintain quality        
                          inspection records.     

  QUA-002                 The system shall        Should
                          maintain ITP references 
                          and inspection status.  

  QUA-003                 The system shall        Should
                          maintain an NCR         
                          register.               

  QUA-004                 NCRs shall support      Should
                          cause, corrective       
                          action, owner, due      
                          date, verification, and 
                          closure.                

  QUA-005                 The system shall track  Could
                          quality observations    
                          and audit findings.     

  QUA-006                 The system shall report Should
                          open, overdue, and      
                          closed NCRs.            
  -----------------------------------------------------------------------

## 4.12 HSE management

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  HSE-001                 The system shall        Should
                          maintain an HSE action  
                          and observation         
                          register.               

  HSE-002                 The system shall record Should
                          incidents and near      
                          misses.                 

  HSE-003                 The system shall track  Could
                          PTW references and      
                          status.                 

  HSE-004                 The system shall track  Could
                          toolbox talks and       
                          safety inspections.     

  HSE-005                 The system shall report Should
                          open and overdue HSE    
                          actions.                

  HSE-006                 The system shall not    Must
                          replace formal site     
                          safety systems or       
                          authorize work.         
  -----------------------------------------------------------------------

## 4.13 Risk and issue management

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  RSK-001                 The system shall        Must
                          maintain a project risk 
                          register.               

  RSK-002                 Risks shall include     Must
                          cause, event,           
                          consequence,            
                          probability, impact,    
                          owner, mitigation, and  
                          status.                 

  RSK-003                 The system shall        Must
                          calculate configurable  
                          risk scores.            

  RSK-004                 The system shall        Should
                          display a configurable  
                          risk heat map.          

  RSK-005                 The system shall        Must
                          maintain an issue       
                          register separate from  
                          the risk register.      

  RSK-006                 Issues shall include    Must
                          priority, owner, due    
                          date, status, and       
                          resolution.             

  RSK-007                 The system shall link   Should
                          risks and issues to     
                          actions and project     
                          activities.             

  RSK-008                 The system shall        Must
                          identify overdue        
                          mitigations and         
                          unresolved critical     
                          issues.                 
  -----------------------------------------------------------------------

## 4.14 Change management

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  CHG-001                 The system shall        Should
                          maintain a change       
                          request register.       

  CHG-002                 Change requests shall   Should
                          identify originator,    
                          reason, description,    
                          and affected areas.     

  CHG-003                 The system shall record Should
                          technical, schedule,    
                          cost, resource, and     
                          quality impacts.        

  CHG-004                 The system shall record Should
                          review and approval     
                          status.                 

  CHG-005                 Approved changes shall  Must
                          be traceable to revised 
                          baselines.              

  CHG-006                 The system shall not    Must
                          automatically modify an 
                          approved baseline       
                          merely because a change 
                          request is submitted.   
  -----------------------------------------------------------------------

## 4.15 Communication, meetings, actions, and decisions

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  COMMS-001               The system shall        Must
                          maintain a meeting      
                          register.               

  COMMS-002               Meetings shall include  Must
                          date, type,             
                          participants, agenda,   
                          and minutes reference.  

  COMMS-003               Meeting actions shall   Must
                          be created and linked   
                          to the originating      
                          meeting.                

  COMMS-004               Actions shall include   Must
                          owner, due date,        
                          priority, status, and   
                          closure evidence.       

  COMMS-005               The system shall        Must
                          maintain a decision     
                          register.               

  COMMS-006               Decisions shall include Should
                          date, decision maker,   
                          rationale, and affected 
                          records.                

  COMMS-007               The system shall        Must
                          identify overdue        
                          actions.                

  COMMS-008               The system shall        Could
                          maintain correspondence 
                          references for client   
                          and vendors.            
  -----------------------------------------------------------------------

## 4.16 Dashboards and reporting

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  REP-001                 The system shall        Must
                          provide an executive    
                          project dashboard.      

  REP-002                 The system shall        Must
                          provide a personal      
                          project-manager         
                          cockpit.                

  REP-003                 The system shall        Should
                          provide engineering,    
                          schedule, procurement,  
                          cost, risk, and quality 
                          views as their modules  
                          become available.       

  REP-004                 Dashboard data shall be Must
                          filterable by project   
                          and reporting date.     

  REP-005                 The system shall        Should
                          generate daily, weekly, 
                          and monthly reports.    

  REP-006                 Reports shall include   Must
                          project identity,       
                          reporting cut-off date, 
                          and generation          
                          timestamp.              

  REP-007                 Reports shall be        Must
                          exportable to Excel,    
                          PDF, and Word.          

  REP-008                 The system shall retain Should
                          historical report       
                          snapshots.              

  REP-009                 The system shall        Must
                          identify missing data   
                          that could make a KPI   
                          incomplete or           
                          misleading.             

  REP-010                 The system shall        Should
                          display the definition  
                          and source of           
                          calculated KPIs.        
  -----------------------------------------------------------------------

## 4.17 Import and export

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  IMP-001                 The system shall import Must
                          supported Excel and CSV 
                          registers.              

  IMP-002                 The system shall        Must
                          validate imported       
                          columns and data types  
                          before committing       
                          records.                

  IMP-003                 The system shall        Must
                          provide an import       
                          preview and error       
                          report.                 

  IMP-004                 The system shall        Must
                          support export of       
                          filtered registers to   
                          Excel/CSV.              

  IMP-005                 The system shall        Must
                          support report export   
                          to PDF and Word.        

  IMP-006                 Failed imports shall    Must
                          not leave partially     
                          committed or            
                          inconsistent records.   
  -----------------------------------------------------------------------

## 4.18 Backup and recovery

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  BAK-001                 The system shall        Must
                          support manual database 
                          backup.                 

  BAK-002                 The system shall        Must
                          support configurable    
                          automatic backups.      

  BAK-003                 The system shall        Must
                          support database        
                          restoration.            

  BAK-004                 Backup files shall be   Must
                          stored separately from  
                          the active database.    

  BAK-005                 The system shall report Must
                          backup success or       
                          failure.                

  BAK-006                 The backup procedure    Must
                          shall account for       
                          linked project files,   
                          not only the database.  
  -----------------------------------------------------------------------

## 4.19 Personal and AI-assisted project tracking

This module provides a lightweight track for personal projects carried
out with Claude and other AI tools. It reuses the core project,
action, decision, document, and reporting functions and adds AI-specific
registers. Engineering-track projects may use the same AI registers.

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  PAI-001                 The system shall        Must
                          support a Personal
                          project track alongside
                          the Engineering track,
                          selectable at project
                          creation and changeable
                          later.

  PAI-002                 Personal-track projects Must
                          shall use a lightweight
                          template in which only
                          user-selected modules
                          are enabled.
                          Procurement,
                          construction, HSE, and
                          commissioning modules
                          shall be hidden by
                          default.

  PAI-003                 Personal projects shall Must
                          store goal or problem
                          statement, definition
                          of done, category,
                          priority, status, start
                          date, target date
                          (optional), and next
                          action.

  PAI-004                 Personal project status Must
                          shall support at least:
                          Idea, Planned, Active,
                          Paused, Blocked,
                          Completed, Abandoned.
                          Values shall be
                          configurable.

  PAI-005                 The system shall        Must
                          maintain an AI tool
                          register: name, vendor,
                          tool type (chat
                          assistant, coding
                          agent, IDE assistant,
                          image/media, API), plan
                          or tier, monthly cost,
                          renewal date, and data-
                          handling notes.

  PAI-006                 Each project shall      Must
                          record the AI tools
                          used and the role of
                          each tool in the
                          project.

  PAI-007                 The system shall        Must
                          maintain an AI work-
                          session log per
                          project: date, tool,
                          model (optional),
                          objective, outcome
                          summary, time spent,
                          follow-up actions, and
                          conversation or session
                          reference.

  PAI-008                 An AI session entry     Should
                          shall be savable with
                          only date, project,
                          tool, and summary, so
                          that quick capture
                          takes under one minute.

  PAI-009                 The system shall store  Must
                          external links per
                          project: AI
                          conversation URLs,
                          Claude Projects,
                          artifacts, Git
                          repositories, local
                          folders, and deployed
                          URLs, each with link
                          type and description.

  PAI-010                 The system shall        Should
                          maintain a reusable
                          prompt and context
                          library: prompts,
                          system instructions,
                          CLAUDE.md files,
                          skills, and agent
                          configurations, with
                          version, tags, linked
                          projects, and
                          effectiveness notes.

  PAI-011                 Work items for personal Must
                          projects shall reuse
                          the action register,
                          with an optional board
                          view by status:
                          Backlog, Next, In
                          progress, Blocked,
                          Done.

  PAI-012                 Personal projects shall Should
                          support lightweight
                          milestones without
                          requiring a schedule
                          baseline.

  PAI-013                 The system shall        Must
                          maintain an outputs
                          register of produced
                          artifacts (code,
                          documents, designs,
                          datasets, prompts),
                          recording the
                          contributing AI tool
                          and verification
                          status: Not reviewed,
                          Reviewed, Tested,
                          Accepted.

  PAI-014                 Decisions informed by   Should
                          AI shall be recorded in
                          the decision register
                          with an AI-input flag
                          and the rationale
                          accepted by the user.

  PAI-015                 The system shall record Should
                          AI spend:
                          subscriptions,
                          allocated to projects
                          by user-defined share
                          or left unallocated,
                          and usage-based API
                          costs per project per
                          month.

  PAI-016                 The system shall        Could
                          support an optional
                          monthly AI spend budget
                          per project and
                          overall.

  PAI-017                 Each project shall have Must
                          a data classification
                          (Public, Personal,
                          Confidential - work,
                          Confidential - client),
                          displayed when AI
                          session or link records
                          are created.

  PAI-018                 The system shall not    Must
                          store API keys,
                          passwords, or access
                          tokens for AI tools.

  PAI-019                 The system shall        Should
                          maintain a lessons-
                          learned log of what
                          worked, what did not,
                          and useful prompt or
                          tool techniques,
                          searchable across
                          projects.

  PAI-020                 The system shall show   Should
                          the last-activity date
                          of each personal
                          project and flag active
                          projects with no
                          activity for a
                          configurable period.

  PAI-021                 The system shall        Should
                          provide a personal
                          portfolio board showing
                          all personal projects
                          by status, priority,
                          next action, last
                          activity, and AI spend.

  PAI-022                 The system shall import Could
                          AI session records from
                          a documented Excel/CSV
                          template.

  PAI-023                 Engineering-track       Should
                          projects shall be able
                          to use the AI session
                          log, links, and outputs
                          register, subject to
                          the data classification
                          display in PAI-017.

  PAI-024                 The system shall import Must
                          AI update files in the
                          epmcs-ai-update JSON
                          format (Section 9.5)
                          from a configurable
                          inbox folder, on start-
                          up and on demand.

  PAI-025                 Session entries, links, Must
                          lessons, and new
                          actions from an update
                          file shall be applied
                          automatically when
                          auto-apply is enabled
                          for that record type.
                          Auto-apply shall be
                          configurable per record
                          type.

  PAI-026                 Proposed project status Must
                          changes, action
                          closures, and output
                          status Accepted shall
                          be held in a review
                          queue and applied only
                          after user
                          confirmation.

  PAI-027                 Each update file shall  Must
                          be processed once,
                          identified by its
                          update_id. Processed
                          files shall be moved to
                          inbox/processed and
                          rejected files to
                          inbox/rejected with an
                          error report.

  PAI-028                 Update files with an    Must
                          unknown project ID
                          shall be held for the
                          user to map to an
                          existing project.
                          Projects shall never be
                          created automatically
                          from an update file.

  PAI-029                 Records created from    Must
                          update files shall
                          store the update_id,
                          source tool, and model,
                          and shall be identified
                          as AI-generated in the
                          interface.

  PAI-030                 Update files containing Must
                          values that resemble
                          API keys, tokens, or
                          passwords, or marked co
                          nfidential_data_include
                          d = true on a project
                          classified Public or
                          Personal, shall be held
                          for review.

  PAI-031                 A null value in an      Must
                          update file shall be
                          stored as unknown and
                          shall not overwrite an
                          existing known value.
  -----------------------------------------------------------------------

------------------------------------------------------------------------

# 5. Business rules and calculation requirements

## 5.1 Project progress

Overall progress shall use weighted progress:

\[ P = `\frac{\sum_{i=1}^{n} w_i p_i}{\sum_{i=1}^{n} w_i}`{=tex} \]

Where:

-   \(P\) = overall progress.
-   (w_i) = approved weight of item (i).
-   (p_i) = actual progress of item (i), expressed as a percentage.

The system shall support: - Equal weighting. - Manually assigned
weights. - Budget-based weighting.

The selected method and approved weights shall be recorded. Weights
shall not silently change after a baseline is approved.

## 5.2 Engineering progress

Engineering progress shall be based on configurable document lifecycle
milestones. An illustrative default is:

  Stage                    Illustrative weight
  ---------------------- ---------------------
  Preparation                              30%
  Internal checking                        15%
  Internal approval                        10%
  Client submission                        15%
  Client approval                          20%
  Final/as-built issue                     10%
  **Total**                           **100%**

These weights shall be configurable by document type and project. A
document shall not receive credit for a milestone that has not been
achieved.

## 5.3 Schedule performance

\[ SV = EV - PV \]

\[ SPI = `\frac{EV}{PV}`{=tex} \]

Where: - EV = Earned Value. - PV = Planned Value. - SV = Schedule
Variance. - SPI = Schedule Performance Index.

A value of SPI below 1 indicates unfavorable schedule performance,
provided the underlying EV and PV data are valid and comparable.

## 5.4 Cost performance

\[ CV = EV - AC \]

\[ CPI = `\frac{EV}{AC}`{=tex} \]

Where: - AC = Actual Cost. - CV = Cost Variance. - CPI = Cost
Performance Index.

A value of CPI below 1 indicates unfavorable cost performance, provided
the data is valid.

The system shall handle zero denominators and missing values explicitly.
It shall not display misleading infinite or fabricated KPI values.

## 5.5 Cost model

The system shall distinguish:

-   Original approved budget.
-   Approved budget changes.
-   Current approved budget.
-   Commitments.
-   Actual expenditure.
-   Estimate to Complete (ETC).
-   Estimate at Completion (EAC).

Illustrative calculation:

\[ EAC = AC + ETC \]

The system shall make the selected forecast method visible. Commitments
and actual expenditure shall not be double-counted.

## 5.6 Risk scoring

\[ Risk Score = Probability `\times `{=tex}Impact \]

The initial scale shall be configurable, with a default 1--5 probability
and impact scale. Risk categories and thresholds shall be configurable
per project.

## 5.7 Schedule logic

The scheduling engine shall: - Validate activity relationships. - Detect
circular dependencies. - Calculate early start/finish and late
start/finish. - Calculate total float. - Identify critical activities
based on configurable float tolerance. - Respect the configured working
calendar. - Clearly identify constraints and manually imposed dates.

The system shall document the scheduling assumptions used in
calculations.

## 5.8 Data status and KPI validity

A KPI shall be marked unavailable or incomplete when required source
data is missing. The system shall not substitute zero for unknown values
unless zero is the actual recorded value.

## 5.9 Personal project health and AI spend

-   **Last activity** shall be the most recent of: AI session date,
    action update, output entry, decision entry, or manually logged
    activity.
-   An **Active** project with no activity for the configured period
    (default 14 days) shall be flagged as stale. Paused projects shall
    not be flagged.
-   **Time spent** shall be the sum of recorded session durations.
    Sessions without a duration shall be reported as incomplete data,
    not as zero (Section 5.8).
-   **Monthly AI spend per project** shall be usage-based costs for the
    project plus its allocated share of subscriptions. Unallocated
    subscription cost shall be reported separately at portfolio level.
-   A personal project may be marked **Completed** only when a
    definition of done is recorded. Outputs still marked Not reviewed
    shall be listed for the user's attention at closure.
-   AI-tool usage counts (for example sessions per tool) shall be
    derived from the session log and shall not be entered separately.

------------------------------------------------------------------------

# 6. Data requirements and database design

## 6.1 Database technology

Initial database: SQLite.

ORM: SQLAlchemy.

Migration management: Alembic.

The design shall allow future migration to PostgreSQL without rewriting
business logic.

## 6.2 Core entities

  -----------------------------------------------------------------------
  Domain                              Proposed entities
  ----------------------------------- -----------------------------------
  Core                                projects, project_settings,
                                      disciplines, users

  Scope                               wbs

  Planning                            activities, activity_dependencies,
                                      milestones, schedule_baselines,
                                      progress_entries

  Engineering                         deliverables, technical_queries,
                                      interfaces, design_reviews

  Documents                           documents, document_revisions,
                                      transmittals, attachments

  Procurement                         vendors, procurement_packages,
                                      rfqs, purchase_orders,
                                      vendor_documents

  Cost                                budgets, budget_changes,
                                      commitments, cost_transactions,
                                      forecasts

  Resources                           resources, resource_assignments,
                                      timesheets

  Construction                        site_reports, installations,
                                      site_instructions

  Commissioning                       systems, equipment, tests,
                                      punch_items, handover_records

  Quality                             inspections, ncrs,
                                      corrective_actions

  HSE                                 incidents, permits,
                                      safety_observations

  Risk                                risks, issues, mitigation_actions

  Change                              change_requests,
                                      change_impact_assessments

  Communication                       meetings, minutes, actions,
                                      decisions, correspondence

  Reporting                           report_snapshots, kpi_snapshots

  Personal & AI                       ai_tools, project_ai_tools,
                                      ai_sessions, external_links,
                                      prompt_assets,
                                      prompt_asset_versions, ai_outputs,
                                      ai_spend, lessons_learned,
                                      ai_update_imports,
                                      ai_update_review_items

  System                              audit_logs, settings,
                                      backup_records
  -----------------------------------------------------------------------

## 6.3 Common record fields

Where applicable, records shall include:

-   Internal unique ID.
-   Project ID.
-   Business/reference ID.
-   Created timestamp.
-   Updated timestamp.
-   Created by / updated by where user identity is available.
-   Status.
-   Archive flag or archived timestamp.
-   Source/import reference where applicable.

## 6.4 Data integrity

-   Primary keys shall be unique.
-   Foreign keys shall be enforced.
-   Required fields shall be validated.
-   Project-specific business IDs shall be unique within the relevant
    register.
-   Date fields shall be validated for logical consistency.
-   Referentially linked records shall not be silently orphaned.
-   Important records shall be archived rather than destructively
    deleted.
-   Database migrations shall be version-controlled.

## 6.5 File storage

The initial system shall store project files in local project folders
and store metadata and file references in the database.

Illustrative structure:

``` text
EPMCS_DATA/
├── database/
│   └── epmcs.sqlite
├── projects/
│   └── PRJ-001/
│       ├── 00_Project_Management/
│       ├── 01_Project_Planning/
│       ├── 02_Engineering/
│       ├── 03_Procurement/
│       ├── 04_Cost_Commercial/
│       ├── 05_Construction/
│       ├── 06_Quality/
│       ├── 07_HSE/
│       ├── 08_Commissioning/
│       ├── 09_Risk_Issue_Change/
│       ├── 10_Communication/
│       ├── 11_Client_Deliverables/
│       └── 12_Project_Closure/
├── inbox/
│   ├── processed/
│   └── rejected/
├── backups/
└── exports/
```

The application shall detect moved or unavailable files and allow the
user to relink them. It shall not assume that a path remains valid after
a project folder is moved.

Personal-track projects shall use a reduced folder structure:

``` text
EPMCS_DATA/projects/PER-001/
├── 00_Brief/
├── 01_Prompts_and_Context/
├── 02_Working_Files/
├── 03_Outputs/
└── 04_Notes_and_Lessons/
```

Git repositories and AI conversations shall be referenced by link and
shall not be copied into the EPMCS data folder.

------------------------------------------------------------------------

# 7. User interface requirements

## 7.1 Main navigation

The application shall provide a consistent navigation structure:

1.  Dashboard.
2.  Projects.
3.  Planning and Schedule.
4.  Engineering.
5.  Procurement.
6.  Cost Control.
7.  Resources.
8.  Construction.
9.  Commissioning.
10. Quality and HSE.
11. Risk, Issues and Changes.
12. Documents and Registers.
13. Reports and Analytics.
14. Settings and Backup.
15. Personal & AI Projects.

Modules may be introduced progressively according to the release plan.

## 7.2 Executive dashboard

The executive dashboard shall display:

-   Overall project progress.
-   Planned versus actual progress.
-   Current approved budget.
-   Actual expenditure and commitments.
-   Forecast final cost.
-   Engineering progress.
-   Procurement progress.
-   Construction progress.
-   Commissioning progress.
-   Open critical risks and issues.
-   Overdue actions.
-   Pending approvals.
-   Upcoming milestones.
-   Management-attention list.

## 7.3 Personal project-manager cockpit

The cockpit shall display:

-   Tasks assigned to the user.
-   Overdue actions.
-   Actions due soon.
-   Pending approvals.
-   Upcoming meetings.
-   Critical technical queries.
-   Vendor follow-ups.
-   Critical risks and issues.
-   Upcoming milestones.
-   Quick links to frequently used registers.
-   Next action for each active personal project.
-   Stale personal projects.
-   AI outputs awaiting review.
-   AI subscriptions renewing soon.

## 7.4 Register interface

Every register should support, where relevant:

-   Create and edit.
-   View details.
-   Search.
-   Sort.
-   Filter.
-   Pagination.
-   Bulk import.
-   Export selected or filtered data.
-   Archive.
-   Change history.
-   Link to related project records.

## 7.5 User experience principles

-   Consistent layouts and terminology.
-   Clear status indicators.
-   Minimal duplicate data entry.
-   Visible validation errors.
-   Confirmation before destructive or baseline-changing actions.
-   Clear distinction between planned, actual, forecast, and approved
    values.
-   Responsive desktop-first layout.
-   Keyboard-friendly data entry where practical.

## 7.6 Personal portfolio board

The personal portfolio board shall display:

-   Personal projects grouped by status, as cards or a table.
-   For each project: priority, next action, last activity, main AI
    tools, open work items, and month-to-date AI spend.
-   Stale-project indicators.
-   A quick-capture form for an AI session entry.
-   Filters by category, AI tool, status, and data classification.

------------------------------------------------------------------------

# 8. Non-functional requirements

## 8.1 Performance

  -----------------------------------------------------------------------
  ID                                  Requirement
  ----------------------------------- -----------------------------------
  NFR-PER-001                         Normal navigation and common
                                      register views should respond
                                      within 2 seconds on the target PC
                                      for typical project datasets.

  NFR-PER-002                         Search and filtering should remain
                                      usable with at least 10,000 records
                                      in a major register.

  NFR-PER-003                         The initial test dataset shall
                                      include at least 5 projects and 500
                                      engineering deliverables.

  NFR-PER-004                         Large imports shall provide
                                      progress or completion feedback.

  NFR-PER-005                         Expensive calculations shall not
                                      unnecessarily block unrelated UI
                                      operations.
  -----------------------------------------------------------------------

Performance targets are provisional and shall be measured on the actual
development computer.

## 8.2 Reliability

-   The application shall validate data before database commits.
-   Database transactions shall be used for multi-record operations.
-   Failed imports shall roll back or clearly report uncommitted
    records.
-   The system shall handle missing files and invalid references
    gracefully.
-   The system shall provide backup and restore functionality.
-   Critical calculations shall have automated tests.

## 8.3 Security and privacy

-   Normal operation shall not require cloud connectivity.
-   Project data shall remain on the user's selected local storage.
-   Confidential project files shall not be uploaded to GitHub.
-   The application shall not transmit project data externally without
    explicit user configuration and consent.
-   Backups shall be stored in a user-controlled location.
-   Sensitive exports shall be handled as project data.
-   Future multi-user functionality shall introduce authentication and
    role-based access control.
-   AI session records and links shall store summaries and references,
    not full conversation transcripts, unless the user explicitly
    attaches them.
-   The project data classification shall be visible when logging AI
    work, as a reminder that confidential engineering or client data
    should only be used with AI tools the user's organization permits.
-   API keys, passwords, and tokens for AI tools shall never be stored
    in the database, project folders, exports, or backups.

## 8.4 Maintainability

-   Modules shall have clear responsibilities.
-   Business logic shall be independent of Streamlit pages.
-   Database schema changes shall use migrations.
-   Code shall follow consistent naming and formatting conventions.
-   Public functions and complex calculations shall be documented.
-   Automated tests shall cover core business logic.

## 8.5 Portability

The initial application shall target Windows. The architecture should
avoid unnecessary Windows-specific dependencies so that later deployment
on Linux is feasible.

## 8.6 Availability and offline operation

The application shall operate locally without an internet connection
after installation. External integrations shall fail gracefully when
unavailable and shall not prevent core project management functions from
working.

## 8.7 Data retention

Project records, document revisions, report snapshots, and audit history
shall be retained until the user archives or removes them according to
the configured retention policy. The application shall warn before
irreversible data deletion.

------------------------------------------------------------------------

# 9. External interface requirements

## 9.1 Excel and CSV

The system shall support: - Template-based register import. - Column
mapping or clearly documented required headers. - Data validation before
import. - Duplicate detection. - Import preview. - Error and warning
report. - Export of filtered register data.

## 9.2 Word and PDF

The reporting engine shall generate: - Project weekly reports. - Monthly
project reports. - Meeting minutes. - Risk reports. - Engineering
progress reports. - Procurement reports. - Cost reports. - Project
closure reports.

Generated reports shall include project identity, document number where
applicable, reporting period, revision/version, and generation date.

## 9.3 Microsoft Project

Microsoft Project integration is deferred. The system should preserve a
schedule data model that can later support exchange of activity IDs,
durations, dates, calendars, and dependencies.

## 9.4 Power BI

Power BI integration is optional and deferred. The application shall
provide clean exportable data and stable identifiers to enable future
analytics.

## 9.5 AI update inbox (epmcs-ai-update/1)

Claude and other AI tools shall update EPMCS by writing JSON files to
the inbox folder (default `EPMCS_DATA/inbox/`). The reference producer
is the `/epmcs-update` Claude skill. EPMCS does not need network access
or credentials for this interface.

-   **File name:** `<YYYY-MM-DDTHHMM>_<project_id>_<tool>.json`.
-   **Encoding:** UTF-8 JSON, one update per file.
-   **Schema identifier:** `"schema": "epmcs-ai-update/1"`. Files with an
    unsupported schema version shall be rejected with a clear message.
-   **Project binding:** by `project.project_id`. A `.epmcs.json` file
    in a repository or working folder may hold the project ID and
    inbox path for the producing tool.

  -----------------------------------------------------------------------
  Section                             Content
  ----------------------------------- -----------------------------------
  source                              Tool, model, conversation
                                      reference, workspace

  project                             Project ID and name

  session                             Date, objective, outcome summary,
                                      duration in minutes and its basis

  project_status                      Proposed status and reason, next
                                      action, blockers, progress note

  actions                             Actions created and actions
                                      completed with evidence

  outputs                             Produced artifacts with type,
                                      location, and verification status

  decisions                           Decision, rationale, AI-input flag

  lessons                             Lesson and category

  links                               Link type, target, description

  milestones                          Milestone name and status

  spend                               Amount, currency, basis

  confidential_data_included          Producer's declaration (true/false)
  -----------------------------------------------------------------------

The complete schema and an example file shall be kept in
`docs/AI_UPDATE_FORMAT.md` and a JSON Schema file in the repository.
Schema changes shall use a new version identifier, and EPMCS shall keep
reading earlier supported versions.

A future MCP server (Section 16) may write the same records directly.
It shall apply the same review and auto-apply rules as the inbox.

------------------------------------------------------------------------

# 10. Alerts and notifications

The system shall identify the following conditions:

  Condition                                           Alert
  --------------------------------------------------- -----------------------
  Activity passes planned finish without completion   Schedule delay
  Deliverable passes submission date                  Engineering delay
  Vendor delivery forecast exceeds required date      Procurement alert
  Forecast cost exceeds current approved budget       Cost warning
  Risk exceeds configured threshold                   Risk escalation
  Action passes due date                              Overdue action
  NCR remains open beyond target                      Quality escalation
  Milestone approaches                                Upcoming milestone
  Linked file cannot be found                         Document-link warning
  Backup fails                                        Backup warning
  Active personal project has no recent activity      Stale project
  AI output remains Not reviewed beyond target        Review reminder
  AI subscription renewal date approaches             Renewal reminder
  AI spend exceeds configured monthly budget          AI spend warning
  AI update awaits review or was rejected             Inbox review

Alert thresholds shall be configurable. Alerts shall distinguish actual
breaches from forecasts and warnings.

Initial release may use in-application alerts. Email and desktop
notifications may be considered later.

------------------------------------------------------------------------

# 11. Document numbering and standard templates

## 11.1 Document numbering convention

Proposed format:

`PROJECT-DISCIPLINE-DOCUMENTTYPE-SEQUENCE-REVISION`

Example:

`ACC01-EL-DRW-001-R00`

Where: - ACC01 = Project identifier. - EL = Electrical discipline. - DRW
= Drawing. - 001 = Sequential number. - R00 = Revision.

Suggested discipline codes:

  Discipline           Code
  -------------------- ------
  Project Management   PM
  Planning             PL
  Mechanical           ME
  Electrical           EL
  Instrumentation      IN
  Civil                CV
  Structural           ST
  Procurement          PR
  Construction         CN
  Quality              QA
  HSE                  HS
  Commissioning        CM

## 11.2 Standard document metadata

Generated controlled documents should support:

-   Project name and number.
-   Document title and number.
-   Revision.
-   Prepared by.
-   Checked by.
-   Approved by.
-   Issue date.
-   Revision description.
-   Approval/status information.

## 11.3 Standard registers

The system shall provide configurable templates for:

1.  Master Project Register.
2.  WBS Register.
3.  Master Schedule.
4.  Milestone Register.
5.  Engineering Deliverables Register.
6.  Drawing Register.
7.  Calculation Register.
8.  Technical Query Register.
9.  Interface Register.
10. Procurement Register.
11. RFQ Register.
12. TBE/CBE Register.
13. Purchase Order Register.
14. Vendor Document Register.
15. Material Delivery Register.
16. Budget Register.
17. Cost Transaction Register.
18. Commitment Register.
19. Risk Register.
20. Issue Register.
21. Action Register.
22. Decision Register.
23. Change Request Register.
24. Meeting Register.
25. NCR Register.
26. Inspection Register.
27. HSE Incident Register.
28. Permit Register.
29. Construction Progress Register.
30. Commissioning Register.
31. Punch List Register.
32. Handover Document Register.
33. Lessons Learned Register.
34. Warranty Register.
35. Personal Project Register.
36. AI Tool Register.
37. AI Session Log.
38. Prompt and Context Library.
39. AI Outputs Register.
40. AI Spend Register.

------------------------------------------------------------------------

# 12. Reporting requirements

## 12.1 Daily report

Shall include: - Reporting date. - Key activities completed. - Planned
activities. - Issues and blockers. - Critical actions. - Site or
engineering highlights where applicable.

## 12.2 Weekly project report

Shall include: - Executive summary. - Overall planned versus actual
progress. - Engineering status. - Procurement status. - Construction and
commissioning status. - Schedule and milestone status. - Cost status
where data is available. - Top risks and issues. - Actions and decisions
required. - Planned activities for the next period.

## 12.3 Monthly project report

Shall include: - Executive summary. - Progress curves. - Schedule
performance. - Cost performance. - Engineering deliverables. -
Procurement and vendor status. - Construction and commissioning. -
Quality and HSE. - Risk and change status. - Forecast and recovery
actions. - Management decisions required.

## 12.4 Reporting snapshots

A report snapshot shall record: - Project ID. - Reporting cut-off
date. - Snapshot creation timestamp. - KPI values used. - Relevant
source record references or snapshot data. - Report version.

A historical report shall not silently change when current project
records are updated later.

## 12.5 Weekly personal review

Shall include: - Active personal projects with status and next
action. - Stale projects. - AI sessions logged in the period, by
project and tool. - Time spent where recorded. - Outputs produced and
their review status. - Decisions and lessons recorded. - AI spend for
the month to date. - Planned focus for the next week.

------------------------------------------------------------------------

# 13. Testing and acceptance criteria

## 13.1 Functional acceptance tests

  -----------------------------------------------------------------------
  Test ID                             Acceptance criterion
  ----------------------------------- -----------------------------------
  AT-001                              Create and manage at least five
                                      independent projects.

  AT-002                              Import at least 500 engineering
                                      deliverables from a supported Excel
                                      template.

  AT-003                              Maintain document revision history
                                      without overwriting prior
                                      revisions.

  AT-004                              Calculate weighted engineering
                                      progress correctly against a known
                                      test case.

  AT-005                              Display schedule activities and
                                      dependencies in a Gantt chart.

  AT-006                              Calculate critical path and float
                                      correctly against a validated test
                                      network.

  AT-007                              Calculate CPI and SPI correctly
                                      against known EV, PV, and AC
                                      values.

  AT-008                              Generate a risk heat map from
                                      stored probability and impact
                                      values.

  AT-009                              Identify overdue actions and
                                      deliverables correctly.

  AT-010                              Generate a weekly project report
                                      with a reporting cut-off date.

  AT-011                              Export filtered registers to Excel.

  AT-012                              Restore a project database backup
                                      successfully.

  AT-013                              Preserve approved baselines when
                                      unapproved changes are entered.

  AT-014                              Operate core functionality without
                                      internet access.

  AT-015                              Detect missing or moved linked
                                      project files.

  AT-016                              Reject invalid or inconsistent
                                      imported data with a useful error
                                      report.

  AT-017                              Create a Personal-track project and
                                      confirm that only the selected
                                      modules are shown.

  AT-018                              Log an AI session with only the
                                      required fields and link it to a
                                      project and tool.

  AT-019                              Flag an active personal project as
                                      stale after the configured
                                      inactivity period, and not flag a
                                      paused one.

  AT-020                              Calculate monthly AI spend per
                                      project from usage costs and
                                      allocated subscription shares
                                      against a known test case.

  AT-021                              Confirm that no API key or token
                                      field exists in the database
                                      schema, exports, or backups.

  AT-022                              Prevent closure of a personal
                                      project without a recorded
                                      definition of done.

  AT-023                              Import a valid AI update file:
                                      session, links, lessons, and new
                                      actions are applied; a proposed
                                      status change waits for
                                      confirmation.

  AT-024                              Re-import the same update file and
                                      confirm that no duplicate records
                                      are created.

  AT-025                              Hold an update file with an unknown
                                      project ID or a value resembling an
                                      API key, and move a malformed file
                                      to inbox/rejected with an error
                                      report.
  -----------------------------------------------------------------------

## 13.2 Synthetic test project

Use a synthetic ACC project as the initial test project.

Suggested test dataset:

  Record type                         Quantity
  --------------------------------- ----------
  Projects                                   5
  Engineering disciplines                    5
  Engineering deliverables                 500
  Procurement packages                      20
  Schedule activities                      100
  Risks                                     15
  Action items                              50
  NCRs                                      10
  Commissioning equipment records           10

The ACC project should include mechanical, electrical, instrumentation,
procurement, vendor documentation, FAT, installation, and commissioning
examples.

Personal-track testing shall add five synthetic personal projects, five
AI tools, 100 AI sessions, 20 prompt-library entries, 30 outputs, and
six months of AI spend records. The EPMCS development project itself
should be tracked as the first real personal project (PER-001) from
the end of Phase 1.

## 13.3 Calculation verification

Calculation tests shall cover: - Weighted progress. - Document milestone
progress. - Schedule dependency logic. - Critical path and float. - CPI
and SPI. - Cost variance and schedule variance. - Risk score. - EAC and
ETC. - Date and working-calendar calculations. - Zero, null, and missing
input cases.

Expected calculation outputs shall be defined independently in test
fixtures.

------------------------------------------------------------------------

# 14. Development roadmap

Assumption: one developer working approximately 15--20 hours per week,
using Claude and other AI tools.

The roadmap is ordered so that EPMCS is useful from the end of Phase 1.
The Personal track comes first because it is small, relies on simple
registers, and lets the user track the EPMCS build itself while the
engineering modules are developed.

  -----------------------------------------------------------------------
  Phase                   Weeks      Release and main deliverables
  ----------------------- ---------- ------------------------------------
  1. Personal Tracker     1--3       v0.1: foundation, Personal track, AI
                                     registers, action board, inbox
                                     import, portfolio board, export,
                                     backup

  2. Personal Plus and    4--6       v0.2: prompt library, AI spend,
  engineering foundation             weekly review, alerts, auto backup;
                                     Engineering project setup, WBS,
                                     document register, Excel import

  3. Planning and         7--9       v0.3: activities, baseline, Gantt,
  engineering                        CPM, EDR, progress

  4. Procurement          10--11     v0.4: vendors, packages, RFQ/PO,
                                     vendor documents, delivery

  5. Cost and project     12--14     v0.5: budget, commitments, EAC, EVM,
  controls                           cash flow, risk, issue, change

  6. Execution and        15--17     v0.6: construction, quality, HSE,
  compliance                         commissioning, handover

  7. Dashboards and       18--19     v0.7: executive dashboard, cockpit,
  reports                            module views, reports, snapshots

  8. Testing and release  20--22     v1.0: validation, recovery tests,
                                     documentation, packaging
  -----------------------------------------------------------------------

The roadmap is indicative. Phases 2 to 8 may be reordered or split
according to need; each phase ends with a usable release.

## 14.1 Phase 1 -- Personal Tracker (v0.1)

**Goal:** a local application the user opens every day to track
personal hobby and AI projects, updated mostly by the `/epmcs-update`
Claude command.

  -----------------------------------------------------------------------
  Work package            Content
  ----------------------- -----------------------------------------------
  Week 1: Foundation      Repository and environment; config; SQLite,
                          SQLAlchemy, Alembic; core models (projects with
                          track and data classification, settings,
                          actions, decisions, lessons, ai_tools,
                          project_ai_tools, ai_sessions, external_links,
                          ai_outputs, ai_update_imports, audit_logs);
                          Streamlit navigation; create, edit, archive and
                          reopen projects.

  Week 2: Personal        AI tool register; quick-capture AI session log;
  registers               links; outputs register with verification
                          status; action board (Backlog, Next, In
                          progress, Blocked, Done); decisions with AI-
                          input flag; lessons; next action and last
                          activity per project.

  Week 3: Automation and  Inbox import of epmcs-ai-update/1 files with
  safety                  review queue, processed and rejected folders;
                          portfolio board as home page; stale-project
                          flag; CSV/Excel export of registers; manual
                          backup and restore; seed data and the EPMCS
                          project itself as PER-001.
  -----------------------------------------------------------------------

Included requirements and tests:

  -----------------------------------------------------------------------
  Area                    Items
  ----------------------- -----------------------------------------------
  Personal track          PRJ-001 to PRJ-004, PRJ-009, PRJ-010; PAI-001
                          to PAI-009, PAI-011, PAI-013, PAI-014, PAI-017
                          to PAI-021 (portfolio board basic), PAI-024 to
                          PAI-031

  Shared functions        COMMS-004, COMMS-005, COMMS-007 (actions,
                          decisions, overdue actions); IMP-004 (export);
                          BAK-001, BAK-003 to BAK-005

  Acceptance tests        AT-009, AT-011, AT-012, AT-014, AT-017 to
                          AT-019, AT-021 to AT-025
  -----------------------------------------------------------------------

Not in Phase 1: Engineering track modules, WBS, scheduling, procurement,
cost, quality, HSE, commissioning, prompt library, AI spend, Excel
import, PDF/Word reports, and automatic backups.

Phase 1 is complete when the user can, for at least one week of real
use:

1.  Create personal projects and see them on the portfolio board.
2.  Run `/epmcs-update` in Claude and see the session, actions,
    outputs, decisions, and lessons appear after import, with status
    changes waiting for confirmation.
3.  Log a session manually in under one minute.
4.  Move work items on the action board and see overdue and stale
    items flagged.
5.  Export registers to Excel and restore from a backup.

## 14.2 Later releases

After Phase 1, capability is added in this order unless re-planned:
Personal Plus (prompt library, AI spend, weekly review, alerts,
automatic backup); Engineering foundation (project setup, WBS,
document control, Excel import); planning and CPM; engineering
deliverables and progress; procurement; cost and EVM; risk, issues,
and changes; construction, quality, HSE, and commissioning; dashboards
and reports; advanced features such as resource loading, document
review workflows, vendor analytics, and template library.

## 14.3 Incremental upgrade rules

1.  The Phase 1 database shall already use the common record fields
    (Section 6.3), project track, business IDs, and audit log, so that
    later modules add tables rather than restructure existing ones.
2.  Every release shall include Alembic migrations that upgrade an
    existing database without data loss.
3.  The application shall create a backup automatically before
    applying a database migration, and shall stop with a clear message
    if the migration fails.
4.  Each release shall be tested by upgrading a copy of a database from
    the previous release.
5.  New modules shall appear in the navigation only when released and
    enabled for the project's track.
6.  The Personal track shall not depend on engineering modules.
7.  The AI update file format shall stay backward compatible; new
    fields shall be optional or use a new schema version.
8.  Each release shall have release notes listing new features,
    migrations, and known limitations.

------------------------------------------------------------------------

# 15. GitHub repository and source-code requirements

The project shall use a modular repository structure.

``` text
EPMCS/
├── README.md
├── LICENSE
├── pyproject.toml
├── requirements.txt
├── .gitignore
├── docs/
│   ├── SRS.md
│   ├── SYSTEM_ARCHITECTURE.md
│   ├── DATABASE_DESIGN.md
│   ├── USER_MANUAL.md
│   ├── KPI_SPECIFICATION.md
│   ├── AI_UPDATE_FORMAT.md
│   └── ROADMAP.md
├── app/
│   ├── main.py
│   ├── config.py
│   ├── pages/
│   ├── database/
│   │   ├── connection.py
│   │   ├── models.py
│   │   ├── repositories/
│   │   └── migrations/
│   ├── services/
│   ├── calculations/
│   ├── integrations/
│   ├── reporting/
│   └── utils/
├── templates/
│   ├── project_templates/
│   ├── register_templates/
│   └── report_templates/
├── tests/
├── scripts/
└── sample_data/
```

The repository shall not contain: - Confidential client documents. -
Real vendor quotations. - Personal or commercially sensitive project
data. - Database files containing real project records. - Credentials,
tokens, or passwords.

Synthetic demonstration data may be committed.

## 15.1 Development process

EPMCS shall be developed with Claude Code in a public GitHub
repository, as follows:

1.  Claude Code works through the phase plans in `docs/plans/`
    independently, using test-first development, and commits locally
    after each task.
2.  The repository shall be synchronised with GitHub in at most two
    sync windows per day (start of day and end of day). This is
    enforced by a Claude Code hook. Force-pushes and history rewrites
    are not allowed.
3.  The owner is involved only for major errors (for example repeated
    test or migration failure, risk of data loss, broken environment)
    and owner decisions (for example changes to frozen decisions in
    Section 17, licensing, repository settings, scope reductions).
    These are recorded in `docs/OWNER_QUESTIONS.md`, and work continues
    on unblocked tasks.
4.  Design choices made by Claude Code are recorded in
    `docs/DECISIONS.md`; progress in `docs/PROGRESS.md`.
5.  A public-safety check shall run before every push to keep real
    project data, database files, local configuration, and secrets out
    of the repository.
6.  At the end of each working day, Claude Code logs the session to the
    owner's EPMCS inbox with `/epmcs-update`.

The working rules are kept in `CLAUDE.md` at the repository root.

------------------------------------------------------------------------

# 16. Future enhancements

The following features are not required for the initial release but
should be considered in the architecture.

  -----------------------------------------------------------------------
  Feature                             Description
  ----------------------------------- -----------------------------------
  Local AI project assistant          Answer project questions from
                                      database records and approved
                                      project files

  AI meeting minutes                  Extract decisions and actions from
                                      meeting notes

  AI document review                  Identify missing or inconsistent
                                      document information

  Delay prediction                    Identify potential schedule
                                      slippage

  Cost forecasting                    Improve forecast of final project
                                      expenditure

  Risk analytics                      Identify emerging project risks

  Vendor analytics                    Analyze vendor delivery and
                                      document performance

  Engineering workload analysis       Identify resource bottlenecks

  Email integration                   Link project correspondence and
                                      follow-ups

  Microsoft Project integration       Import/export schedules

  Power BI integration                Advanced analytics

  Local document RAG                  Search project specifications and
                                      technical documents

  AI conversation import              Import session summaries from AI-
                                      tool conversation exports, such as
                                      Claude or ChatGPT data exports

  Git activity sync                   Read commit activity from linked
                                      repositories to update last
                                      activity

  EPMCS MCP server                    Let Claude and other MCP-capable
                                      tools read and update EPMCS records
                                      with user consent

  AI usage import                     Import usage and cost data from AI
                                      provider billing exports
  -----------------------------------------------------------------------

AI-generated information shall be clearly identified as generated or
inferred. It shall provide references to source records and documents
where possible. AI shall not approve engineering documents, authorize
work, or change project baselines autonomously.

------------------------------------------------------------------------

# 17. Key design decisions to freeze

  Area                  Baseline decision
  --------------------- ------------------------------------------------
  Product purpose       Personal engineering project management system
  Scope                 Integrated EPC lifecycle
  Initial language      Python
  User interface        Streamlit
  Database              SQLite
  ORM                   SQLAlchemy
  Architecture          Modular monolith
  Visualization         Plotly
  Data processing       Pandas and NumPy
  Scheduling            Dedicated Python CPM calculation service
  Document storage      Local project folders with database references
  Reporting             Excel, Word, PDF
  Data exchange         Excel and CSV
  Source control        GitHub
  Deployment            Windows local application
  Internet dependency   None for core operation
  Future database       PostgreSQL-compatible architecture
  Future frontend       Replaceable without rewriting core services
  Project tracks        Engineering and Personal/AI in one database

## 17.1 Non-negotiable engineering controls

1.  **Baseline control:** Approved schedule, cost, and progress
    baselines shall not be overwritten without a traceable change
    process.
2.  **Revision control:** Engineering documents shall retain their
    revision history.
3.  **Audit trail:** Important changes to dates, budgets, progress,
    approvals, and statuses shall be traceable.
4.  **Progress integrity:** Progress shall be calculated from approved
    weights and objective completion criteria.
5.  **Data integrity:** Records shall have valid relationships, unique
    identifiers, and validated fields.
6.  **Reporting integrity:** Reports shall retain their cut-off date and
    calculation assumptions.
7.  **Backup integrity:** The database and linked project files shall be
    included in a recoverable backup strategy.
8.  **AI accountability:** AI-produced outputs and AI-informed
    decisions shall be identified as such and shall carry a human
    review status.

------------------------------------------------------------------------

# 18. Open decisions for detailed design

The following items should be resolved during detailed design, without
blocking the initial database and Phase 1 work:

  -----------------------------------------------------------------------
  ID                      Decision                Recommended starting
                                                  point
  ----------------------- ----------------------- -----------------------
  OD-001                  Project currency        Configurable per
                                                  project

  OD-002                  Working calendar        Monday--Friday,
                                                  configurable holidays

  OD-003                  Progress weighting      Manually approved
                                                  weights

  OD-004                  Engineering document    Configurable
                          workflow                stage-based workflow

  OD-005                  Risk matrix             5 × 5 configurable
                                                  matrix

  OD-006                  Document storage        External project
                                                  folders

  OD-007                  Backup frequency        Daily when data
                                                  changes, plus manual
                                                  backup

  OD-008                  User access             Single user initially

  OD-009                  Schedule import         Manual entry and
                                                  Excel/CSV initially

  OD-010                  Report branding         Configurable
                                                  project/company header

  OD-011                  Personal project ID     PER-001, separate from
                          prefix                  engineering project IDs

  OD-012                  Stale-project threshold 14 days, configurable

  OD-013                  Subscription cost       Unallocated by default;
                          allocation              manual percentage per
                                                  project

  OD-014                  Conversation storage    Link and summary only;
                                                  no transcripts

  OD-015                  Default auto-apply set  Sessions, links,
                                                  lessons, and new
                                                  actions auto; status
                                                  changes and closures
                                                  confirmed
  -----------------------------------------------------------------------

------------------------------------------------------------------------

# 19. Definition of done

EPMCS v1.0 shall be considered ready for practical personal use when:

-   Phase 1 and the agreed later modules are implemented.
-   All mandatory acceptance tests pass.
-   Core calculations have verified test cases.
-   Project data remains isolated by project.
-   Approved baselines and document revisions are protected.
-   Excel import/export works with documented templates.
-   PDF and Word reports can be generated.
-   Database and project-file backup and restoration are tested.
-   The application works offline on the target Windows computer.
-   User documentation and installation instructions are available.
-   No known critical data-integrity defects remain.
-   Personal AI projects can be created, tracked, and reviewed through
    the Personal track, including updates from the `/epmcs-update`
    command, and acceptance tests AT-017 to AT-025 pass.

------------------------------------------------------------------------

# 20. Conclusion

EPMCS shall provide a centralized, configurable, and reusable
environment for managing engineering and industrial projects from
initiation to handover.

The initial development shall deliver a usable personal project
tracker in Phase 1. Project setup, WBS, document control, engineering
deliverables, scheduling, procurement, cost, construction, quality,
HSE, commissioning, and reporting capabilities shall then be introduced
through modular releases on the same database.

The system shall prioritize reliable project data, transparent
calculations, traceable decisions, controlled baselines, and practical
reporting over unnecessary complexity.

EPMCS shall also act as the user's single tracker for personal
projects built with Claude and other AI tools, keeping their goals,
AI sessions, outputs, decisions, and costs alongside engineering work.

**Document end --- EPMCS-SRS-001, Version 1.2**
