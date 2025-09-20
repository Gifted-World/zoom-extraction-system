# WordPress.com Dashboard Integration Guide for GenWise Attendance Tracking

## Overview
This guide details the implementation of a WordPress.com dashboard for GenWise education course administration, featuring real-time attendance analytics from the automated Zoom extraction system.

## Data Sources

### Primary Google Sheets
1. **Consolidated Attendance Sheet**: `1QM1ewE6GbPxX0iiqdW0XbSXjBB4bGhgxbYp84Dn8xO8`
   - Contains: Meeting UUID, Topic, Date, Duration, Host info, Participant details
   - Updates: Daily via automated extraction
   - Filters: Excludes waiting room participants

2. **Registration Sheet**: `1tjE5qY3mOVVklOcHcFcTEpUEJylplz4GKxSmmNmghZA`
   - Contains: Student registrations with school affiliations
   - Used for: Matching participants to schools

## Phase 1: Google Data Studio Dashboard (1-2 days)

### Step 1: Create Data Studio Dashboard

1. **Access Data Studio**:
   ```
   https://datastudio.google.com
   ```
   Use the same Google account that has access to the sheets

2. **Create New Report**:
   - Click "Create" → "Report"
   - Name: "GenWise Course Analytics Dashboard"

3. **Connect Data Sources**:
   ```
   Add data → Google Sheets
   - Source 1: Consolidated Attendance (1QM1ewE6GbPxX0iiqdW0XbSXjBB4bGhgxbYp84Dn8xO8)
   - Source 2: Registration Sheet (1tjE5qY3mOVVklOcHcFcTEpUEJylplz4GKxSmmNmghZA)
   ```

### Step 2: Dashboard Components

#### A. Program Analytics Section
```
Component: Scorecard Grid
Metrics:
- Primary Math Attendance: 84.6%
- Middle School Math: 85.7%
- Primary Science: Pending (starts Sep 20)
- MS Science: Pending (starts Sep 20)

Formula for attendance rate:
COUNT_DISTINCT(participant_email WHERE status != 'in_waiting_room') /
COUNT_DISTINCT(registration_email) * 100
```

#### B. School Performance Table
```
Component: Table with Heat Map
Dimensions: School Name (from registration)
Metrics:
- Total Students Registered
- Sessions Attended
- Average Attendance %
- Last Session Date

Top Schools:
- SNS.edu.in: 23 students
- Sanskritithegurukul.in: 18 students
- PSBB Schools: 6 students
```

#### C. Session Timeline Chart
```
Component: Time Series Line Chart
X-axis: Meeting Date
Y-axis: Participant Count
Breakdown: Program Name
Filters: Date range, Program selector
```

#### D. Participant Journey Tracker
```
Component: Funnel Chart
Stages:
1. Registered (129 total)
2. First Session Attended
3. 50% Sessions Attended
4. 75% Sessions Attended
5. Perfect Attendance
```

#### E. Real-time Metrics
```
Components: Scorecards
- Today's Sessions: Count
- Active Participants Today: Count
- This Week's Attendance: %
- Month-to-Date Performance: %
```

### Step 3: Dashboard Filters

```yaml
Global Filters:
  - Date Range Picker (default: Last 30 days)
  - Program Selector (Primary Math, MS Math, etc.)
  - School Filter (multi-select)
  - Host Email Filter (for different instructors)

Page-level Filters:
  - Session Status (Completed/Upcoming)
  - Account Type (Primary/Personal)
```

### Step 4: Calculated Fields

```sql
-- Attendance Rate by Program
CASE
  WHEN meeting_topic CONTAINS "Primary Math" THEN "Primary Math"
  WHEN meeting_topic CONTAINS "Middle School Math" THEN "MS Math"
  WHEN meeting_topic CONTAINS "Primary Science" THEN "Primary Science"
  WHEN meeting_topic CONTAINS "MS Science" THEN "MS Science"
  ELSE "Other"
END

-- School Extraction from Email
CASE
  WHEN participant_email CONTAINS "sns.edu.in" THEN "SNS School"
  WHEN participant_email CONTAINS "sanskritithegurukul" THEN "Sanskriti"
  WHEN participant_email CONTAINS "psbb" THEN "PSBB Schools"
  ELSE "Other Schools"
END

-- Engagement Score (0-100)
(participant_duration_seconds / meeting_duration_minutes / 60) * 100
```

## Phase 2: WordPress.com Integration

### Prerequisites
- WordPress.com Business Plan (required for iframe embeds)
- Administrator access to genwise.in

### Step 1: Prepare Data Studio for Embedding

1. **Set Sharing Permissions**:
   ```
   Data Studio Report → Share → Get Report Link
   - Enable: "Anyone with link can view"
   - Copy embed URL
   ```

2. **Configure Embed Settings**:
   ```
   File → Embed report
   Width: 100%
   Height: 800px minimum
   Enable interactivity: Yes
   ```

### Step 2: Create WordPress Page

1. **Create Private Page**:
   ```php
   // Page settings
   Title: "Course Analytics Dashboard"
   Slug: /course-analytics
   Visibility: Private
   Template: Full Width (no sidebar)
   ```

2. **Add Custom HTML Block**:
   ```html
   <!-- GenWise Analytics Dashboard -->
   <div class="genwise-dashboard-container" style="width: 100%; min-height: 800px;">
     <iframe
       width="100%"
       height="800"
       src="YOUR_DATA_STUDIO_EMBED_URL"
       frameborder="0"
       style="border:0"
       allowfullscreen
       sandbox="allow-storage-access-by-user-activation allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox">
     </iframe>
   </div>

   <style>
   .genwise-dashboard-container {
     margin: 20px 0;
     background: #f5f5f5;
     border-radius: 8px;
     padding: 10px;
     box-shadow: 0 2px 4px rgba(0,0,0,0.1);
   }

   @media (max-width: 768px) {
     .genwise-dashboard-container iframe {
       height: 600px;
     }
   }
   </style>
   ```

### Step 3: Set Up User Roles

1. **Create Course Administrator Role**:
   ```php
   // Using Members plugin or custom code
   Role Name: course_administrator
   Capabilities:
   - read_private_pages
   - view_course_analytics
   - export_attendance_data
   ```

2. **Assign Role to Sowmya**:
   ```
   Users → sowmya@genwise.in → Role: Course Administrator
   ```

### Step 4: Add WordPress Admin Menu

1. **Install Code Snippets Plugin** (if not using custom theme):
   ```
   Plugins → Add New → Search "Code Snippets"
   ```

2. **Add Menu Item Code**:
   ```php
   add_action('admin_menu', 'genwise_add_analytics_menu');

   function genwise_add_analytics_menu() {
       // Check if user has permission
       if (!current_user_can('view_course_analytics')) {
           return;
       }

       add_menu_page(
           'Course Analytics',           // Page title
           'Course Analytics',           // Menu title
           'view_course_analytics',      // Capability
           'genwise-analytics',          // Menu slug
           'genwise_analytics_redirect', // Callback function
           'dashicons-chart-area',       // Icon
           30                            // Position
       );
   }

   function genwise_analytics_redirect() {
       wp_redirect('/course-analytics');
       exit;
   }
   ```

### Step 5: Mobile Optimization

```css
/* Add to WordPress Customizer → Additional CSS */
.genwise-dashboard-container {
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
}

.genwise-dashboard-container iframe {
  min-width: 320px;
}

/* Responsive adjustments */
@media (max-width: 480px) {
  .genwise-dashboard-container iframe {
    height: 500px;
  }
}

@media (min-width: 481px) and (max-width: 768px) {
  .genwise-dashboard-container iframe {
    height: 650px;
  }
}

@media (min-width: 769px) {
  .genwise-dashboard-container iframe {
    height: 850px;
  }
}
```

## Phase 3: School-Level Access (Future)

### Multi-Tenant Structure

```yaml
School Accounts:
  SNS School:
    Email: admin@sns.edu.in
    View: Only SNS student data
    Dashboard: /school-analytics/sns

  Sanskriti:
    Email: admin@sanskritithegurukul.in
    View: Only Sanskriti student data
    Dashboard: /school-analytics/sanskriti

  PSBB:
    Email: admin@psbb.ac.in
    View: Only PSBB student data
    Dashboard: /school-analytics/psbb
```

### Implementation Approach

1. **Data Studio Row-Level Security**:
   ```sql
   -- Create filtered views per school
   CREATE VIEW sns_attendance AS
   SELECT * FROM attendance
   WHERE participant_email LIKE '%sns.edu.in%'
   ```

2. **WordPress Dynamic Routing**:
   ```php
   function genwise_school_dashboard_router() {
       $user_email = wp_get_current_user()->user_email;
       $school_domain = substr(strrchr($user_email, "@"), 1);

       $dashboard_urls = [
           'sns.edu.in' => 'SNS_DATA_STUDIO_URL',
           'sanskritithegurukul.in' => 'SANSKRITI_DATA_STUDIO_URL',
           'psbb.ac.in' => 'PSBB_DATA_STUDIO_URL'
       ];

       return $dashboard_urls[$school_domain] ?? 'DEFAULT_URL';
   }
   ```

## Security Considerations

1. **Data Protection**:
   - Use WordPress private pages
   - Implement user role verification
   - Enable WordPress 2FA for admin accounts

2. **Iframe Security**:
   - Use sandbox attribute
   - Implement Content Security Policy
   - Regular security audits

3. **Data Privacy**:
   - Anonymize student data where possible
   - Implement data retention policies
   - Comply with educational data regulations

## Maintenance & Updates

### Daily Tasks
- Monitor automated extraction (1 AM & 3 AM)
- Verify Data Studio refresh (automatic)

### Weekly Tasks
- Review attendance trends
- Check for data anomalies
- Update school mappings if needed

### Monthly Tasks
- Generate attendance reports
- Review dashboard performance
- Update user permissions

## Troubleshooting

### Common Issues

1. **Dashboard Not Loading**:
   ```
   - Check Data Studio sharing settings
   - Verify WordPress Business plan active
   - Test embed URL independently
   ```

2. **Data Not Updating**:
   ```
   - Check extraction logs: /logs/
   - Verify Google Sheets connection
   - Force Data Studio refresh
   ```

3. **Permission Errors**:
   ```
   - Verify user role assignments
   - Check page visibility settings
   - Review capability mappings
   ```

## Support Contacts

- **Technical Issues**: Rajesh (System Administrator)
- **Dashboard Access**: Sowmya (sowmya@genwise.in)
- **Data Questions**: Use attendance sheet comments

## Next Steps

1. **Immediate** (Day 1):
   - Create Data Studio dashboard
   - Connect data sources
   - Build core visualizations

2. **Short-term** (Week 1):
   - WordPress integration
   - User role setup
   - Mobile optimization

3. **Long-term** (Month 1):
   - School-level dashboards
   - Advanced analytics
   - Automated reporting

## Appendix: Quick Links

- Attendance Sheet: [View Sheet](https://docs.google.com/spreadsheets/d/1QM1ewE6GbPxX0iiqdW0XbSXjBB4bGhgxbYp84Dn8xO8)
- Registration Sheet: [View Sheet](https://docs.google.com/spreadsheets/d/1tjE5qY3mOVVklOcHcFcTEpUEJylplz4GKxSmmNmghZA)
- WordPress Admin: https://genwise.in/wp-admin
- Data Studio: https://datastudio.google.com