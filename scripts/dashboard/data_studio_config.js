/**
 * Google Data Studio Dashboard Configuration
 * For GenWise Course Analytics
 *
 * This script provides the configuration for calculated fields,
 * custom formulas, and dashboard components
 */

// Dashboard Configuration
const DASHBOARD_CONFIG = {
    name: "GenWise Course Analytics Dashboard",
    dataSources: {
        attendance: {
            sheetId: "1QM1ewE6GbPxX0iiqdW0XbSXjBB4bGhgxbYp84Dn8xO8",
            sheetName: "Consolidated Attendance Report",
            description: "Main attendance tracking data"
        },
        registration: {
            sheetId: "1tjE5qY3mOVVklOcHcFcTEpUEJylplz4GKxSmmNmghZA",
            sheetName: "Registration Data",
            description: "Student registration with school info"
        }
    }
};

// Calculated Fields for Data Studio
const CALCULATED_FIELDS = {

    // Program Classification
    program_name: {
        name: "Program Name",
        formula: `
        CASE
            WHEN CONTAINS_TEXT(meeting_topic, "Primary") AND CONTAINS_TEXT(meeting_topic, "Math") THEN "Primary Math"
            WHEN CONTAINS_TEXT(meeting_topic, "Middle") AND CONTAINS_TEXT(meeting_topic, "Math") THEN "Middle School Math"
            WHEN CONTAINS_TEXT(meeting_topic, "Primary") AND CONTAINS_TEXT(meeting_topic, "Science") THEN "Primary Science"
            WHEN CONTAINS_TEXT(meeting_topic, "MS") AND CONTAINS_TEXT(meeting_topic, "Science") THEN "Middle School Science"
            ELSE "Other"
        END`,
        type: "DIMENSION"
    },

    // School Identification from Email
    school_name: {
        name: "School Name",
        formula: `
        CASE
            WHEN CONTAINS_TEXT(LOWER(participant_email), "sns.edu.in") THEN "SNS School"
            WHEN CONTAINS_TEXT(LOWER(participant_email), "sanskritithegurukul") THEN "Sanskriti The Gurukul"
            WHEN CONTAINS_TEXT(LOWER(participant_email), "psbb") THEN "PSBB Schools"
            WHEN CONTAINS_TEXT(LOWER(participant_email), "dav") THEN "DAV School"
            WHEN CONTAINS_TEXT(LOWER(participant_email), "kv") THEN "Kendriya Vidyalaya"
            WHEN participant_email IS NULL OR participant_email = "" THEN "Email Not Provided"
            ELSE "Other Schools"
        END`,
        type: "DIMENSION"
    },

    // Engagement Score (0-100)
    engagement_score: {
        name: "Engagement Score",
        formula: `
        CASE
            WHEN meeting_duration_minutes > 0 THEN
                MIN(100, (CAST(participant_duration_seconds AS NUMBER) / (CAST(meeting_duration_minutes AS NUMBER) * 60)) * 100)
            ELSE 0
        END`,
        type: "METRIC",
        aggregation: "AVERAGE"
    },

    // Attendance Status
    attendance_status: {
        name: "Attendance Status",
        formula: `
        CASE
            WHEN status = "in_meeting" AND CAST(participant_duration_seconds AS NUMBER) >= (CAST(meeting_duration_minutes AS NUMBER) * 60 * 0.8) THEN "Full Attendance"
            WHEN status = "in_meeting" AND CAST(participant_duration_seconds AS NUMBER) >= (CAST(meeting_duration_minutes AS NUMBER) * 60 * 0.5) THEN "Partial Attendance"
            WHEN status = "in_meeting" THEN "Brief Attendance"
            WHEN status = "in_waiting_room" THEN "Waiting Room Only"
            ELSE "Did Not Attend"
        END`,
        type: "DIMENSION"
    },

    // Session Week Number
    session_week: {
        name: "Session Week",
        formula: `WEEK(PARSE_DATE("%Y-%m-%d", meeting_date))`,
        type: "DIMENSION"
    },

    // Time of Day Category
    session_time_category: {
        name: "Session Time Category",
        formula: `
        CASE
            WHEN HOUR(PARSE_DATETIME("%Y-%m-%d %H:%M:%S", join_time)) < 12 THEN "Morning (Before 12 PM)"
            WHEN HOUR(PARSE_DATETIME("%Y-%m-%d %H:%M:%S", join_time)) < 17 THEN "Afternoon (12-5 PM)"
            ELSE "Evening (After 5 PM)"
        END`,
        type: "DIMENSION"
    },

    // Active Participant Flag
    is_active_participant: {
        name: "Is Active Participant",
        formula: `
        CASE
            WHEN status != "in_waiting_room" AND CAST(participant_duration_seconds AS NUMBER) > 300 THEN 1
            ELSE 0
        END`,
        type: "METRIC",
        aggregation: "SUM"
    },

    // Days Since Last Session
    days_since_session: {
        name: "Days Since Session",
        formula: `DATE_DIFF(TODAY(), PARSE_DATE("%Y-%m-%d", meeting_date))`,
        type: "METRIC"
    }
};

// Filters Configuration
const FILTERS = {
    globalFilters: [
        {
            name: "Date Range",
            field: "meeting_date",
            type: "DATE_RANGE",
            default: "LAST_30_DAYS"
        },
        {
            name: "Program Filter",
            field: "program_name",
            type: "MULTI_SELECT",
            allowAll: true
        },
        {
            name: "School Filter",
            field: "school_name",
            type: "MULTI_SELECT",
            allowAll: true
        },
        {
            name: "Exclude Waiting Room",
            field: "status",
            type: "EXCLUDE",
            values: ["in_waiting_room"],
            default: true
        }
    ],

    pageFilters: {
        attendancePage: [
            {
                name: "Minimum Duration",
                field: "participant_duration_seconds",
                type: "NUMERIC_RANGE",
                min: 300,
                description: "Filter participants who stayed at least 5 minutes"
            }
        ],
        schoolPage: [
            {
                name: "School Email Domain",
                field: "participant_email",
                type: "CONTAINS"
            }
        ]
    }
};

// Chart Configurations
const CHARTS = {

    // Key Metrics Scorecards
    scorecards: [
        {
            id: "primary_math_attendance",
            metric: "COUNT_DISTINCT(participant_email)",
            filter: "program_name = 'Primary Math' AND status != 'in_waiting_room'",
            comparison: "PREVIOUS_PERIOD",
            label: "Primary Math Attendance"
        },
        {
            id: "ms_math_attendance",
            metric: "COUNT_DISTINCT(participant_email)",
            filter: "program_name = 'Middle School Math' AND status != 'in_waiting_room'",
            comparison: "PREVIOUS_PERIOD",
            label: "Middle School Math Attendance"
        },
        {
            id: "overall_engagement",
            metric: "AVG(engagement_score)",
            format: "PERCENT",
            label: "Average Engagement"
        },
        {
            id: "total_sessions",
            metric: "COUNT_DISTINCT(meeting_uuid)",
            label: "Total Sessions"
        }
    ],

    // Time Series Charts
    timeSeries: {
        attendanceTrend: {
            xAxis: "meeting_date",
            yAxis: "COUNT_DISTINCT(participant_email)",
            breakdown: "program_name",
            chartType: "LINE",
            smoothing: true,
            title: "Daily Attendance Trend by Program"
        },
        engagementTrend: {
            xAxis: "meeting_date",
            yAxis: "AVG(engagement_score)",
            breakdown: "program_name",
            chartType: "AREA",
            title: "Engagement Score Trend"
        }
    },

    // Tables
    tables: {
        schoolPerformance: {
            dimensions: ["school_name"],
            metrics: [
                "COUNT_DISTINCT(participant_email) AS total_students",
                "COUNT_DISTINCT(meeting_uuid) AS sessions_attended",
                "AVG(engagement_score) AS avg_engagement",
                "MAX(meeting_date) AS last_session"
            ],
            sorting: "total_students DESC",
            heatMap: "avg_engagement",
            title: "School Performance Summary"
        },
        participantDetails: {
            dimensions: ["participant_name", "participant_email", "school_name"],
            metrics: [
                "COUNT_DISTINCT(meeting_uuid) AS sessions_count",
                "SUM(participant_duration_seconds)/3600 AS total_hours",
                "AVG(engagement_score) AS avg_engagement"
            ],
            sorting: "sessions_count DESC",
            pageSize: 25,
            title: "Participant Attendance Details"
        }
    },

    // Pie/Donut Charts
    pieCharts: {
        schoolDistribution: {
            dimension: "school_name",
            metric: "COUNT_DISTINCT(participant_email)",
            chartType: "DONUT",
            showLegend: true,
            title: "Student Distribution by School"
        },
        attendanceBreakdown: {
            dimension: "attendance_status",
            metric: "COUNT(participant_name)",
            chartType: "PIE",
            title: "Attendance Status Breakdown"
        }
    },

    // Funnel Chart for Student Journey
    funnel: {
        studentJourney: {
            stages: [
                {
                    name: "Registered",
                    metric: "COUNT_DISTINCT(registration.student_email)"
                },
                {
                    name: "Attended First Session",
                    metric: "COUNT_DISTINCT(CASE WHEN session_count >= 1 THEN participant_email END)"
                },
                {
                    name: "Regular Attendee (50%+)",
                    metric: "COUNT_DISTINCT(CASE WHEN attendance_rate >= 0.5 THEN participant_email END)"
                },
                {
                    name: "Highly Engaged (75%+)",
                    metric: "COUNT_DISTINCT(CASE WHEN attendance_rate >= 0.75 THEN participant_email END)"
                },
                {
                    name: "Perfect Attendance",
                    metric: "COUNT_DISTINCT(CASE WHEN attendance_rate = 1 THEN participant_email END)"
                }
            ],
            title: "Student Attendance Journey"
        }
    }
};

// Color Schemes
const COLOR_SCHEMES = {
    primary: {
        programs: {
            "Primary Math": "#4285F4",      // Blue
            "Middle School Math": "#34A853", // Green
            "Primary Science": "#FBBC04",    // Yellow
            "Middle School Science": "#EA4335" // Red
        },
        schools: {
            "SNS School": "#1A73E8",
            "Sanskriti The Gurukul": "#5F6368",
            "PSBB Schools": "#34A853",
            "Other Schools": "#DADCE0"
        }
    },

    heatMaps: {
        engagement: {
            low: "#FCE4EC",      // Light pink
            medium: "#F8BBD0",   // Medium pink
            high: "#E91E63"      // Dark pink
        },
        attendance: {
            low: "#FFEBEE",      // Light red
            medium: "#FFCDD2",   // Medium red
            high: "#4CAF50"      // Green
        }
    }
};

// Export configuration for use in Data Studio
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        DASHBOARD_CONFIG,
        CALCULATED_FIELDS,
        FILTERS,
        CHARTS,
        COLOR_SCHEMES
    };
}

// Helper function to generate Data Studio formula
function generateFormula(fieldConfig) {
    console.log(`Field: ${fieldConfig.name}`);
    console.log(`Formula: ${fieldConfig.formula}`);
    console.log(`Type: ${fieldConfig.type}`);
    console.log('---');
}

// Generate all formulas for easy copying to Data Studio
console.log("=== CALCULATED FIELDS FOR DATA STUDIO ===\n");
Object.values(CALCULATED_FIELDS).forEach(generateFormula);