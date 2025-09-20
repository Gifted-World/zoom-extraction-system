# Dashboard Implementation Checklist

## Day 1: Google Data Studio Setup (4-6 hours)

### Morning (2-3 hours)
- [ ] **Access Google Data Studio**
  - Go to https://datastudio.google.com
  - Sign in with Google account that has Sheet access

- [ ] **Connect Data Sources**
  ```
  1. Click "Create" → "Report"
  2. Add data source → Google Sheets
  3. Connect Attendance Sheet: 1QM1ewE6GbPxX0iiqdW0XbSXjBB4bGhgxbYp84Dn8xO8
  4. Connect Registration Sheet: 1tjE5qY3mOVVklOcHcFcTEpUEJylplz4GKxSmmNmghZA
  ```

- [ ] **Create Calculated Fields**
  - Program Name classification
  - School Name extraction
  - Engagement Score calculation
  - Attendance Status categorization
  - Copy formulas from `scripts/dashboard/data_studio_config.js`

### Afternoon (2-3 hours)
- [ ] **Build Core Visualizations**

  **Page 1: Overview**
  - [ ] 4 Scorecards (Primary Math, MS Math, Total Students, Schools)
  - [ ] Time series attendance chart
  - [ ] School distribution donut chart

  **Page 2: Detailed Analytics**
  - [ ] School performance table with heat map
  - [ ] Student attendance funnel
  - [ ] Session timeline chart

  **Page 3: Individual Tracking**
  - [ ] Participant details table
  - [ ] Engagement score distribution
  - [ ] Attendance status breakdown

- [ ] **Configure Filters**
  - [ ] Date range picker (default: Last 30 days)
  - [ ] Program multi-select
  - [ ] School multi-select
  - [ ] Exclude waiting room filter (automatic)

- [ ] **Apply Styling**
  - [ ] GenWise color scheme
  - [ ] Responsive layout
  - [ ] Mobile-friendly design

## Day 2: WordPress Integration (3-4 hours)

### Morning (2 hours)
- [ ] **Prepare WordPress Site**
  - [ ] Verify Business Plan active on genwise.in
  - [ ] Access WordPress admin: https://genwise.in/wp-admin

- [ ] **Install Integration Code**
  - [ ] Create child theme or use Code Snippets plugin
  - [ ] Add PHP code from `wordpress_integration.php`
  - [ ] Activate custom roles

- [ ] **Configure Data Studio for Embedding**
  - [ ] File → Share → Get shareable link
  - [ ] Enable "Anyone with link can view"
  - [ ] File → Embed report → Copy embed code
  - [ ] Note the embed URL

### Afternoon (1-2 hours)
- [ ] **Create Dashboard Pages**

  **Admin Dashboard Page**
  - [ ] Create private page: /course-analytics
  - [ ] Add HTML embed code with iframe
  - [ ] Test responsive design

  **Settings Configuration**
  - [ ] Go to Settings → GenWise Analytics
  - [ ] Enter Data Studio embed URL
  - [ ] Save Sheet IDs

  **User Setup**
  - [ ] Create/update user: sowmya@genwise.in
  - [ ] Assign "Course Administrator" role
  - [ ] Test login and access

- [ ] **Final Testing**
  - [ ] Test dashboard loading
  - [ ] Verify filter functionality
  - [ ] Check mobile responsiveness
  - [ ] Test data refresh

## Day 3: Optimization & Documentation (2-3 hours)

### Morning (1-2 hours)
- [ ] **Performance Optimization**
  - [ ] Set Data Studio refresh schedule (every hour)
  - [ ] Optimize embed size for different screens
  - [ ] Add loading indicators

- [ ] **Security Hardening**
  - [ ] Enable 2FA for admin accounts
  - [ ] Review user permissions
  - [ ] Set up activity logging

### Afternoon (1 hour)
- [ ] **Documentation & Training**
  - [ ] Create user guide for Sowmya
  - [ ] Document filter usage
  - [ ] Create troubleshooting guide
  - [ ] Schedule training session

## Quick Win Items (Can do immediately)

### 15-Minute Tasks
- [ ] Create Google Data Studio account
- [ ] Open attendance sheet to verify access
- [ ] Check WordPress admin access

### 30-Minute Tasks
- [ ] Create first Data Studio report
- [ ] Connect attendance sheet
- [ ] Create first scorecard visualization

### 1-Hour Tasks
- [ ] Build complete overview page
- [ ] Set up all filters
- [ ] Create WordPress test page

## Testing Checklist

### Data Accuracy
- [ ] Primary Math shows 84.6% attendance
- [ ] Middle School Math shows 85.7% attendance
- [ ] Total participant count matches (129)
- [ ] School counts are correct (SNS: 23, Sanskriti: 18, PSBB: 6)

### Functionality
- [ ] Date filters work correctly
- [ ] Program filters show right data
- [ ] School filters isolate properly
- [ ] Waiting room participants excluded

### User Experience
- [ ] Dashboard loads in < 3 seconds
- [ ] Mobile view is readable
- [ ] Filters are intuitive
- [ ] Export functions work

## Support Resources

### Data Studio Help
- Calculated fields: Copy from `data_studio_config.js`
- Color schemes: Use provided hex codes
- Formula issues: Check field names match exactly

### WordPress Issues
- Plugin conflicts: Deactivate other plugins temporarily
- Embed not showing: Check Business plan active
- Permission errors: Verify user roles

### Data Issues
- Missing data: Run `just update-attendance`
- Incorrect counts: Check waiting room filter
- Sync problems: Verify sheet permissions

## Success Metrics

### Day 1 Complete When:
- ✅ Data Studio dashboard shows all visualizations
- ✅ Filters work correctly
- ✅ Data matches expected values

### Day 2 Complete When:
- ✅ Dashboard embedded in WordPress
- ✅ Sowmya can access via admin menu
- ✅ Mobile view works properly

### Day 3 Complete When:
- ✅ Documentation complete
- ✅ Performance optimized
- ✅ User trained on system

## Emergency Contacts

- **Technical Issues**: Check logs in `/logs/` directory
- **Data Problems**: Review attendance sheet directly
- **Access Issues**: Verify Google/WordPress permissions

## Notes Section

Use this space to track:
- [ ] Data Studio Report URL: _______________
- [ ] Embed URL: _______________
- [ ] WordPress Page URL: _______________
- [ ] Issues encountered: _______________
- [ ] Solutions found: _______________