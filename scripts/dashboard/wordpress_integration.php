<?php
/**
 * GenWise Analytics Dashboard WordPress Integration
 *
 * This code should be added to your WordPress theme's functions.php file
 * or installed as a custom plugin for genwise.in
 *
 * Requirements:
 * - WordPress.com Business Plan (for custom plugins/code)
 * - Administrator access to genwise.in
 */

// =============================================================================
// 1. CUSTOM USER ROLES AND CAPABILITIES
// =============================================================================

/**
 * Create custom roles for course management
 */
function genwise_setup_custom_roles() {
    // Remove role first to ensure clean setup
    remove_role('course_administrator');
    remove_role('school_administrator');

    // Course Administrator Role (for Sowmya and other course admins)
    add_role(
        'course_administrator',
        'Course Administrator',
        array(
            'read' => true,
            'view_course_analytics' => true,
            'export_attendance_data' => true,
            'manage_course_settings' => true,
            'view_all_schools' => true,
            'edit_posts' => false,
            'edit_pages' => false
        )
    );

    // School Administrator Role (for individual school admins)
    add_role(
        'school_administrator',
        'School Administrator',
        array(
            'read' => true,
            'view_school_analytics' => true,
            'export_school_data' => true,
            'view_own_school_only' => true,
            'edit_posts' => false,
            'edit_pages' => false
        )
    );

    // Add custom capabilities to Administrator role
    $admin = get_role('administrator');
    if ($admin) {
        $admin->add_cap('view_course_analytics');
        $admin->add_cap('export_attendance_data');
        $admin->add_cap('manage_course_settings');
        $admin->add_cap('view_all_schools');
        $admin->add_cap('view_school_analytics');
    }
}
add_action('init', 'genwise_setup_custom_roles');

// =============================================================================
// 2. ADMIN MENU FOR ANALYTICS DASHBOARD
// =============================================================================

/**
 * Add Analytics menu to WordPress admin
 */
function genwise_add_analytics_menu() {
    // Main menu for Course Administrators
    if (current_user_can('view_course_analytics')) {
        add_menu_page(
            'Course Analytics Dashboard',
            'Course Analytics',
            'view_course_analytics',
            'genwise-analytics',
            'genwise_render_analytics_dashboard',
            'dashicons-chart-area',
            30
        );

        // Submenu items
        add_submenu_page(
            'genwise-analytics',
            'Attendance Report',
            'Attendance',
            'view_course_analytics',
            'genwise-attendance',
            'genwise_render_attendance_page'
        );

        add_submenu_page(
            'genwise-analytics',
            'School Performance',
            'Schools',
            'view_course_analytics',
            'genwise-schools',
            'genwise_render_schools_page'
        );

        add_submenu_page(
            'genwise-analytics',
            'Export Data',
            'Export',
            'export_attendance_data',
            'genwise-export',
            'genwise_render_export_page'
        );
    }

    // Separate menu for School Administrators
    if (current_user_can('view_school_analytics') && !current_user_can('view_course_analytics')) {
        add_menu_page(
            'School Dashboard',
            'School Analytics',
            'view_school_analytics',
            'school-analytics',
            'genwise_render_school_dashboard',
            'dashicons-welcome-learn-more',
            35
        );
    }
}
add_action('admin_menu', 'genwise_add_analytics_menu');

// =============================================================================
// 3. DASHBOARD RENDERING FUNCTIONS
// =============================================================================

/**
 * Main analytics dashboard page
 */
function genwise_render_analytics_dashboard() {
    // Get Data Studio embed URL from settings
    $embed_url = get_option('genwise_datastudio_url', '');

    ?>
    <div class="wrap">
        <h1>GenWise Course Analytics Dashboard</h1>

        <?php if (empty($embed_url)): ?>
            <div class="notice notice-warning">
                <p>Please configure the Data Studio embed URL in settings.</p>
            </div>
        <?php else: ?>

        <div class="genwise-dashboard-wrapper">
            <!-- Dashboard Stats Summary -->
            <div class="genwise-stats-row">
                <div class="stat-box">
                    <h3>Primary Math</h3>
                    <div class="stat-value">84.6%</div>
                    <div class="stat-label">Attendance Rate</div>
                </div>
                <div class="stat-box">
                    <h3>Middle School Math</h3>
                    <div class="stat-value">85.7%</div>
                    <div class="stat-label">Attendance Rate</div>
                </div>
                <div class="stat-box">
                    <h3>Total Students</h3>
                    <div class="stat-value">129</div>
                    <div class="stat-label">Active Participants</div>
                </div>
                <div class="stat-box">
                    <h3>Schools</h3>
                    <div class="stat-value">15+</div>
                    <div class="stat-label">Participating</div>
                </div>
            </div>

            <!-- Embedded Data Studio Dashboard -->
            <div class="genwise-iframe-container">
                <iframe
                    src="<?php echo esc_url($embed_url); ?>"
                    width="100%"
                    height="900"
                    frameborder="0"
                    style="border:0"
                    allowfullscreen
                    sandbox="allow-storage-access-by-user-activation allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox">
                </iframe>
            </div>

            <!-- Quick Actions -->
            <div class="genwise-actions">
                <a href="<?php echo admin_url('admin.php?page=genwise-export'); ?>" class="button button-primary">
                    Export Data
                </a>
                <a href="https://docs.google.com/spreadsheets/d/1QM1ewE6GbPxX0iiqdW0XbSXjBB4bGhgxbYp84Dn8xO8"
                   target="_blank" class="button">
                    View Raw Data
                </a>
                <button onclick="genwise_refresh_dashboard()" class="button">
                    Refresh Dashboard
                </button>
            </div>
        </div>

        <?php endif; ?>
    </div>

    <style>
        .genwise-dashboard-wrapper {
            max-width: 1400px;
            margin: 20px 0;
        }

        .genwise-stats-row {
            display: flex;
            gap: 20px;
            margin-bottom: 30px;
            flex-wrap: wrap;
        }

        .stat-box {
            flex: 1;
            min-width: 200px;
            background: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            text-align: center;
        }

        .stat-box h3 {
            margin: 0 0 10px 0;
            color: #333;
            font-size: 14px;
            font-weight: 600;
        }

        .stat-value {
            font-size: 32px;
            font-weight: bold;
            color: #2271b1;
            margin: 10px 0;
        }

        .stat-label {
            color: #666;
            font-size: 12px;
            text-transform: uppercase;
        }

        .genwise-iframe-container {
            background: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            margin-bottom: 20px;
        }

        .genwise-actions {
            display: flex;
            gap: 10px;
            justify-content: center;
            padding: 20px;
        }

        @media (max-width: 768px) {
            .genwise-stats-row {
                flex-direction: column;
            }

            .genwise-iframe-container iframe {
                height: 600px;
            }
        }
    </style>

    <script>
        function genwise_refresh_dashboard() {
            document.querySelector('.genwise-iframe-container iframe').src =
                document.querySelector('.genwise-iframe-container iframe').src;
        }
    </script>
    <?php
}

/**
 * School-specific dashboard
 */
function genwise_render_school_dashboard() {
    $current_user = wp_get_current_user();
    $user_email = $current_user->user_email;
    $school_domain = genwise_get_school_from_email($user_email);

    ?>
    <div class="wrap">
        <h1>School Analytics Dashboard - <?php echo esc_html($school_domain); ?></h1>

        <div class="genwise-school-dashboard">
            <?php
            // Get school-specific Data Studio URL based on domain
            $school_embed_url = genwise_get_school_dashboard_url($school_domain);

            if ($school_embed_url): ?>
                <iframe
                    src="<?php echo esc_url($school_embed_url); ?>"
                    width="100%"
                    height="800"
                    frameborder="0"
                    style="border:0"
                    allowfullscreen>
                </iframe>
            <?php else: ?>
                <div class="notice notice-info">
                    <p>Dashboard for your school is being prepared. Please check back later.</p>
                </div>
            <?php endif; ?>
        </div>
    </div>
    <?php
}

/**
 * Attendance report page
 */
function genwise_render_attendance_page() {
    ?>
    <div class="wrap">
        <h1>Attendance Report</h1>

        <div class="genwise-attendance-filters">
            <form method="get" action="">
                <input type="hidden" name="page" value="genwise-attendance">

                <label>Date Range:</label>
                <input type="date" name="start_date" value="<?php echo esc_attr($_GET['start_date'] ?? date('Y-m-01')); ?>">
                <input type="date" name="end_date" value="<?php echo esc_attr($_GET['end_date'] ?? date('Y-m-d')); ?>">

                <label>Program:</label>
                <select name="program">
                    <option value="">All Programs</option>
                    <option value="primary_math">Primary Math</option>
                    <option value="ms_math">Middle School Math</option>
                    <option value="primary_science">Primary Science</option>
                    <option value="ms_science">Middle School Science</option>
                </select>

                <button type="submit" class="button">Filter</button>
            </form>
        </div>

        <!-- Attendance table will be populated via AJAX or direct sheet API -->
        <div id="genwise-attendance-table">
            <p>Loading attendance data...</p>
        </div>
    </div>
    <?php
}

/**
 * Export functionality page
 */
function genwise_render_export_page() {
    ?>
    <div class="wrap">
        <h1>Export Attendance Data</h1>

        <div class="genwise-export-options">
            <h3>Select Export Format:</h3>

            <form method="post" action="<?php echo admin_url('admin-post.php'); ?>">
                <?php wp_nonce_field('genwise_export_data'); ?>
                <input type="hidden" name="action" value="genwise_export_attendance">

                <div class="export-option">
                    <label>
                        <input type="radio" name="format" value="csv" checked>
                        CSV (Excel Compatible)
                    </label>
                </div>

                <div class="export-option">
                    <label>
                        <input type="radio" name="format" value="pdf">
                        PDF Report
                    </label>
                </div>

                <div class="export-option">
                    <label>
                        <input type="radio" name="format" value="json">
                        JSON (Raw Data)
                    </label>
                </div>

                <h3>Date Range:</h3>
                <input type="date" name="start_date" required>
                <input type="date" name="end_date" required>

                <p>
                    <button type="submit" class="button button-primary">Export Data</button>
                </p>
            </form>
        </div>
    </div>
    <?php
}

// =============================================================================
// 4. HELPER FUNCTIONS
// =============================================================================

/**
 * Get school domain from email
 */
function genwise_get_school_from_email($email) {
    $domain = substr(strrchr($email, "@"), 1);

    $school_mapping = array(
        'sns.edu.in' => 'SNS School',
        'sanskritithegurukul.in' => 'Sanskriti The Gurukul',
        'psbb.ac.in' => 'PSBB Schools',
        'dav.edu.in' => 'DAV School',
        'kv.edu.in' => 'Kendriya Vidyalaya'
    );

    return $school_mapping[$domain] ?? 'Unknown School';
}

/**
 * Get school-specific dashboard URL
 */
function genwise_get_school_dashboard_url($school_name) {
    $school_urls = array(
        'SNS School' => get_option('genwise_sns_dashboard_url', ''),
        'Sanskriti The Gurukul' => get_option('genwise_sanskriti_dashboard_url', ''),
        'PSBB Schools' => get_option('genwise_psbb_dashboard_url', '')
    );

    return $school_urls[$school_name] ?? '';
}

// =============================================================================
// 5. SETTINGS PAGE
// =============================================================================

/**
 * Add settings page for dashboard configuration
 */
function genwise_add_settings_page() {
    add_options_page(
        'GenWise Analytics Settings',
        'GenWise Analytics',
        'manage_options',
        'genwise-analytics-settings',
        'genwise_render_settings_page'
    );
}
add_action('admin_menu', 'genwise_add_settings_page');

/**
 * Render settings page
 */
function genwise_render_settings_page() {
    if (isset($_POST['submit'])) {
        update_option('genwise_datastudio_url', sanitize_url($_POST['datastudio_url']));
        update_option('genwise_attendance_sheet_id', sanitize_text_field($_POST['attendance_sheet_id']));
        update_option('genwise_registration_sheet_id', sanitize_text_field($_POST['registration_sheet_id']));

        echo '<div class="notice notice-success"><p>Settings saved successfully!</p></div>';
    }

    ?>
    <div class="wrap">
        <h1>GenWise Analytics Settings</h1>

        <form method="post" action="">
            <?php wp_nonce_field('genwise_settings'); ?>

            <table class="form-table">
                <tr>
                    <th scope="row">Data Studio Embed URL</th>
                    <td>
                        <input type="url" name="datastudio_url"
                               value="<?php echo esc_attr(get_option('genwise_datastudio_url')); ?>"
                               class="regular-text" />
                        <p class="description">Enter the embed URL from Google Data Studio</p>
                    </td>
                </tr>

                <tr>
                    <th scope="row">Attendance Sheet ID</th>
                    <td>
                        <input type="text" name="attendance_sheet_id"
                               value="<?php echo esc_attr(get_option('genwise_attendance_sheet_id', '1QM1ewE6GbPxX0iiqdW0XbSXjBB4bGhgxbYp84Dn8xO8')); ?>"
                               class="regular-text" />
                    </td>
                </tr>

                <tr>
                    <th scope="row">Registration Sheet ID</th>
                    <td>
                        <input type="text" name="registration_sheet_id"
                               value="<?php echo esc_attr(get_option('genwise_registration_sheet_id', '1tjE5qY3mOVVklOcHcFcTEpUEJylplz4GKxSmmNmghZA')); ?>"
                               class="regular-text" />
                    </td>
                </tr>
            </table>

            <?php submit_button(); ?>
        </form>
    </div>
    <?php
}

// =============================================================================
// 6. SHORTCODES FOR FRONT-END DISPLAY
// =============================================================================

/**
 * Shortcode to display dashboard on front-end pages
 */
function genwise_dashboard_shortcode($atts) {
    // Check if user has permission
    if (!is_user_logged_in() || !current_user_can('view_course_analytics')) {
        return '<p>Please log in to view the analytics dashboard.</p>';
    }

    $atts = shortcode_atts(array(
        'height' => '800',
        'type' => 'full'
    ), $atts);

    $embed_url = get_option('genwise_datastudio_url', '');

    if (empty($embed_url)) {
        return '<p>Dashboard configuration pending.</p>';
    }

    ob_start();
    ?>
    <div class="genwise-dashboard-embed" style="width: 100%; min-height: <?php echo esc_attr($atts['height']); ?>px;">
        <iframe
            src="<?php echo esc_url($embed_url); ?>"
            width="100%"
            height="<?php echo esc_attr($atts['height']); ?>"
            frameborder="0"
            style="border:0"
            allowfullscreen>
        </iframe>
    </div>
    <?php
    return ob_get_clean();
}
add_shortcode('genwise_analytics', 'genwise_dashboard_shortcode');

// =============================================================================
// 7. AJAX HANDLERS
// =============================================================================

/**
 * AJAX handler for refreshing dashboard data
 */
function genwise_ajax_refresh_dashboard() {
    check_ajax_referer('genwise_ajax_nonce', 'nonce');

    if (!current_user_can('view_course_analytics')) {
        wp_die('Unauthorized');
    }

    // Trigger Data Studio refresh or fetch latest data
    $response = array(
        'success' => true,
        'message' => 'Dashboard refreshed successfully',
        'timestamp' => current_time('mysql')
    );

    wp_send_json($response);
}
add_action('wp_ajax_genwise_refresh_dashboard', 'genwise_ajax_refresh_dashboard');

// =============================================================================
// 8. EXPORT HANDLERS
// =============================================================================

/**
 * Handle attendance data export
 */
function genwise_handle_export() {
    if (!current_user_can('export_attendance_data')) {
        wp_die('Unauthorized');
    }

    check_admin_referer('genwise_export_data');

    $format = sanitize_text_field($_POST['format']);
    $start_date = sanitize_text_field($_POST['start_date']);
    $end_date = sanitize_text_field($_POST['end_date']);

    // Here you would fetch data from Google Sheets API
    // and format it according to the requested format

    switch ($format) {
        case 'csv':
            header('Content-Type: text/csv');
            header('Content-Disposition: attachment; filename="attendance_' . date('Y-m-d') . '.csv"');
            // Output CSV data
            break;

        case 'pdf':
            // Generate PDF using library like TCPDF
            break;

        case 'json':
            header('Content-Type: application/json');
            header('Content-Disposition: attachment; filename="attendance_' . date('Y-m-d') . '.json"');
            // Output JSON data
            break;
    }

    exit;
}
add_action('admin_post_genwise_export_attendance', 'genwise_handle_export');

// =============================================================================
// 9. ACTIVATION/DEACTIVATION HOOKS
// =============================================================================

/**
 * Plugin activation
 */
function genwise_analytics_activate() {
    genwise_setup_custom_roles();
    flush_rewrite_rules();
}
register_activation_hook(__FILE__, 'genwise_analytics_activate');

/**
 * Plugin deactivation
 */
function genwise_analytics_deactivate() {
    remove_role('course_administrator');
    remove_role('school_administrator');
    flush_rewrite_rules();
}
register_deactivation_hook(__FILE__, 'genwise_analytics_deactivate');

// =============================================================================
// 10. ENQUEUE SCRIPTS AND STYLES
// =============================================================================

/**
 * Enqueue admin scripts and styles
 */
function genwise_enqueue_admin_assets($hook) {
    if (strpos($hook, 'genwise') === false) {
        return;
    }

    wp_enqueue_style(
        'genwise-admin-styles',
        plugin_dir_url(__FILE__) . 'assets/admin.css',
        array(),
        '1.0.0'
    );

    wp_enqueue_script(
        'genwise-admin-scripts',
        plugin_dir_url(__FILE__) . 'assets/admin.js',
        array('jquery'),
        '1.0.0',
        true
    );

    wp_localize_script('genwise-admin-scripts', 'genwise_ajax', array(
        'url' => admin_url('admin-ajax.php'),
        'nonce' => wp_create_nonce('genwise_ajax_nonce')
    ));
}
add_action('admin_enqueue_scripts', 'genwise_enqueue_admin_assets');