# GenWise Dashboard - Next Steps Implementation Plan

## ✅ Completed
- Fixed dashboard with accurate Sep 2025 data
- Corrected participant terminology and counts
- Added Registration sheet integration
- School-Wise Details with session/cumulative attendance
- Data Studio setup guide with exact formulas

## 🚀 Immediate Next Steps (This Week)

### Phase 1: Google Data Studio Dashboard Creation (1-2 days)

#### Day 1: Create Data Studio Dashboard
1. **Access Data Studio**
   - Go to https://datastudio.google.com
   - Sign in with Google account that has sheet access

2. **Connect Data Sources**
   ```
   Add Data Source → Google Sheets:
   - Attendance Sheet: 1QM1ewE6GbPxX0iiqdW0XbSXjBB4bGhgxbYp84Dn8xO8
   - Registration Sheet: 1tjE5qY3mOVVklOcHcFcTEpUEJylplz4GKxSmmNmghZA
   ```

3. **Create Key Calculated Fields**
   ```sql
   -- Sep 2025 Programs Filter
   CASE
     WHEN CONTAINS_TEXT(meeting_topic, "My Misconception Mentor - Maths (Primary School)") THEN "Primary Math"
     WHEN CONTAINS_TEXT(meeting_topic, "My Misconception Mentor") AND CONTAINS_TEXT(meeting_topic, "Middle School") THEN "Middle School Math"
     WHEN CONTAINS_TEXT(meeting_topic, "Primary Science") THEN "Primary Science"
     WHEN CONTAINS_TEXT(meeting_topic, "MS Science") THEN "MS Science"
     ELSE NULL
   END

   -- School Classification
   CASE
     WHEN CONTAINS_TEXT(LOWER(participant_email), "sns.edu.in") THEN "SNS School"
     WHEN CONTAINS_TEXT(LOWER(participant_email), "sanskritithegurukul") THEN "Sanskriti The Gurukul"
     WHEN CONTAINS_TEXT(LOWER(participant_email), "psbb") THEN "PSBB Schools"
     ELSE "Other Schools"
   END

   -- Active Participants (in_meeting only)
   CASE
     WHEN status = "in_meeting" THEN participant_email
     ELSE NULL
   END
   ```

4. **Set Essential Filters**
   - Date Filter: `meeting_date >= "2025-09-13"`
   - Program Filter: Sep 2025 Programs ≠ NULL
   - Status Filter: Exclude waiting room participants

5. **Build Dashboard Components**
   - **4 Scorecards**: Registered participants by program
   - **School-Wise Table**: Total, Active, Session, Cumulative attendance
   - **Participant Lists**: Filterable by program/school
   - **Session Date Filter**: Dropdown with actual session dates

#### Day 2: Dashboard Refinement
1. **Add Session vs Cumulative Attendance**
   ```sql
   -- Current Session Attendance
   COUNT_DISTINCT(CASE WHEN meeting_date = MAX(meeting_date) AND status = "in_meeting" THEN participant_email END)

   -- Cumulative Attendance
   COUNT_DISTINCT(CASE WHEN status = "in_meeting" THEN participant_email END)
   ```

2. **Create Program-Specific Views**
   - Primary Math participants
   - Middle School Math participants
   - Combined view with filters

3. **Test and Validate Data**
   - Verify participant counts match registration sheet
   - Check attendance calculations
   - Test all filters

### Phase 2: WordPress Integration (1-2 days)

#### Day 3: WordPress Setup
1. **Prepare Data Studio for Embedding**
   - File → Share → "Anyone with link can view"
   - File → Embed report → Copy embed URL

2. **WordPress Implementation**
   - Install PHP code from `wordpress_integration.php`
   - Create private page: `/course-analytics`
   - Add Data Studio embed iframe

3. **User Access Setup**
   - Create/update user: sowmya@genwise.in
   - Assign "Course Administrator" role
   - Test dashboard access

#### Day 4: Testing & Optimization
1. **Functionality Testing**
   - Dashboard loading speed
   - Filter responsiveness
   - Mobile compatibility
   - Data refresh

2. **User Training**
   - Guide Sowmya through dashboard features
   - Document common tasks
   - Set up feedback process

## 📈 Future Enhancements (Weeks 2-4)

### Week 2: Advanced Analytics
1. **Enhanced Metrics**
   - Participant engagement scores
   - Session duration analysis
   - Drop-off rate tracking
   - Program completion rates

2. **Automated Reporting**
   - Weekly attendance summaries
   - Monthly performance reports
   - Alert system for low attendance

### Week 3: School-Level Dashboards
1. **Multi-Tenant Setup**
   - School-specific dashboard views
   - Row-level security in Data Studio
   - School admin user accounts

2. **School Administrator Access**
   - SNS admin: only SNS participant data
   - Sanskriti admin: only Sanskriti data
   - PSBB admin: only PSBB data

### Week 4: Integration & Automation
1. **Automated Data Pipeline**
   - Real-time sync between sheets
   - Automated attendance calculations
   - Data quality monitoring

2. **API Integration**
   - Direct Zoom API to Data Studio
   - Registration system integration
   - Notification system

## 🔧 Technical Implementation Details

### Data Studio Configuration
```yaml
Data Sources:
  - Attendance: 1QM1ewE6GbPxX0iiqdW0XbSXjBB4bGhgxbYp84Dn8xO8
  - Registration: 1tjE5qY3mOVVklOcHcFcTEpUEJylplz4GKxSmmNmghZA

Key Filters:
  - Date: meeting_date >= "2025-09-13"
  - Status: status = "in_meeting"
  - Programs: Sep 2025 programs only

Dashboard Pages:
  1. Overview (scorecards, key metrics)
  2. School-Wise Details (performance table)
  3. Participant Lists (filterable)
```

### WordPress Setup
```php
Required:
  - Business Plan (for iframe embeds)
  - Custom user roles
  - Private page protection
  - Mobile-responsive design

User Roles:
  - Course Administrator (Sowmya)
  - School Administrator (future)
  - Viewer (read-only access)
```

## 📊 Success Metrics

### Week 1 Success Criteria
- ✅ Data Studio dashboard operational
- ✅ WordPress integration complete
- ✅ Sowmya has full access
- ✅ All metrics display correctly

### Week 2 Success Criteria
- ✅ Advanced analytics working
- ✅ Automated reporting active
- ✅ Performance optimized

### Month 1 Success Criteria
- ✅ School-level access implemented
- ✅ Full automation pipeline
- ✅ User adoption successful

## 🔍 Quality Assurance Checklist

### Data Accuracy
- [ ] Participant counts match registration sheet
- [ ] Active participants = in_meeting status only
- [ ] Session dates correspond to actual sessions
- [ ] School classifications are correct

### Functionality
- [ ] All filters work correctly
- [ ] Dashboard loads in <3 seconds
- [ ] Mobile view is usable
- [ ] Export functions operational

### User Experience
- [ ] Intuitive navigation
- [ ] Clear labeling
- [ ] Helpful tooltips
- [ ] Error handling

## 🆘 Troubleshooting Guide

### Common Issues
1. **Dashboard Not Loading**
   - Check Data Studio sharing settings
   - Verify WordPress Business plan
   - Test embed URL independently

2. **Data Discrepancies**
   - Verify sheet permissions
   - Check filter logic
   - Compare with source data

3. **Access Problems**
   - Review user role assignments
   - Check page visibility settings
   - Verify authentication

### Support Resources
- **Technical**: Check system logs in `/logs/`
- **Data**: Review source sheets directly
- **Access**: Verify Google/WordPress permissions

## 📅 Timeline Summary

| Phase | Duration | Tasks | Deliverable |
|-------|----------|-------|-------------|
| Phase 1 | 2 days | Data Studio dashboard | Working analytics dashboard |
| Phase 2 | 2 days | WordPress integration | Admin dashboard access |
| Week 2 | 5 days | Advanced features | Enhanced analytics |
| Week 3 | 5 days | School-level access | Multi-tenant system |
| Week 4 | 5 days | Automation & API | Full automation |

## 🎯 Priority Actions for Tomorrow

1. **Create Data Studio account and connect sheets**
2. **Build first scorecard visualization**
3. **Test attendance data filtering**
4. **Create school-wise performance table**
5. **Set up WordPress test environment**

The foundation is complete - time to build the production dashboard! 🚀