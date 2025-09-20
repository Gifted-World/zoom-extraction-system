# WordPress.com API access limitations for page creation revealed

WordPress.com's API restrictions for page creation stem from a fundamental architectural difference between hosted and self-hosted WordPress installations. **Users on Commerce plans ($45/month) should have full API access for page creation, but authentication requirements and endpoint differences often cause unexpected failures**. The platform divides sites into "Public" (Free/Personal/Premium) and "Atomic" (Business/Commerce/Enterprise) infrastructures, with vastly different API capabilities. This investigation reveals that most page creation failures result from using incorrect API endpoints or authentication methods rather than plan limitations.

## The two WordPress.com worlds: Public vs Atomic sites

WordPress.com operates two distinct infrastructures that fundamentally affect API access. Public sites on Free, Personal, and Premium plans route all API requests through a centralized proxy at `public-api.wordpress.com`, limiting functionality to basic content management with restricted authentication options. These sites cannot directly access the standard WordPress REST API endpoints that developers expect from self-hosted installations.

**Atomic sites on Business and Commerce plans function almost identically to self-hosted WordPress**, providing direct API access through custom domains at `https://[custom-domain]/wp-json/`. Commerce plan users specifically receive full WordPress REST API functionality plus WooCommerce API endpoints, supporting all standard authentication methods including Application Passwords, OAuth2, and API keys. The distinction explains why many users encounter unexpected restrictions despite paying for premium plans.

The authentication architecture differs significantly between these tiers. Public sites support only limited OAuth2 implementation with basic scopes, while Atomic sites enable the full range of WordPress authentication methods introduced since version 5.6. This includes the increasingly popular Application Passwords feature, though WordPress.com requires converting these to OAuth2 tokens through a specific grant flow rather than using them directly.

## Why page creation fails: Authentication and endpoint confusion  

The primary reason page creation fails via API on WordPress.com involves using incorrect endpoints and authentication formats. **WordPress.com doesn't use the standard `/wp-json/wp/v2/pages` endpoint that works on self-hosted sites**. Instead, the platform requires either `https://public-api.wordpress.com/rest/v1.1/sites/{site_id}/posts/new` for Public sites or properly authenticated requests to Atomic site endpoints.

Common error messages reveal specific issues. The `rest_cannot_create` error typically indicates attempting to use WordPress.org API patterns on WordPress.com infrastructure. A `403 Forbidden` response suggests valid authentication but insufficient privileges, often because the OAuth2 token lacks proper scopes. The `401 Unauthorized` error points to missing or incorrectly formatted authentication headers, particularly the required `Authorization: Bearer {token}` format.

Authentication complexity compounds these issues. WordPress.com requires registering applications to obtain OAuth2 credentials, then exchanging Application Passwords for bearer tokens through a specific grant flow. This multi-step process differs dramatically from self-hosted WordPress, where Application Passwords work directly with basic authentication. Many developers familiar with standard WordPress development encounter these differences without clear documentation explaining the distinctions.

## Current pricing tiers determine API capabilities

WordPress.com's 2024-2025 pricing structure directly correlates with API access levels, creating a clear hierarchy of capabilities. Free plans offer no authenticated write access, limiting users to read-only public API endpoints. Personal plans at $4/month add basic OAuth2 support but maintain significant restrictions on content creation. Premium plans at $8/month enhance OAuth2 capabilities but still route through the centralized API proxy with limitations.

**The crucial jump occurs at the Business plan ($25/month), which transforms sites to Atomic infrastructure**. This change enables direct WordPress REST API access, custom plugin installation supporting 50,000+ options, theme development capabilities, and all standard authentication methods. Sites gain 200GB storage and can implement custom API endpoints through plugins, matching self-hosted WordPress functionality.

Commerce plans at $45/month build upon Business features by adding WooCommerce REST API access, e-commerce specific endpoints for products and orders, advanced payment processing APIs, and specialized authentication via WooCommerce Consumer Keys. These plans target serious e-commerce operations requiring programmatic inventory management and order processing.

Enterprise pricing starting at $25,000/year removes all limitations, providing custom infrastructure, dedicated support, and negotiable API rate limits. This tier targets organizations requiring guaranteed uptime, compliance certifications, and extensive customization beyond standard WordPress capabilities.

## Platform comparison reveals stark API differences

Self-hosted WordPress provides unlimited API flexibility that WordPress.com cannot match below Enterprise tiers. **Self-hosted installations offer complete REST API access to all endpoints, custom endpoint creation, modifiable rate limits, and access to 59,000+ plugins** that can extend functionality arbitrarily. Developers can implement bulk operations beyond 100-item limits, create custom authentication systems, and directly manipulate databases for mass content creation.

WordPress.com imposes hard-coded limitations even on premium plans. The platform restricts API responses to 100 items maximum regardless of plan, preventing efficient bulk operations. Custom endpoint creation remains impossible without Business or higher plans. Plugin restrictions on lower tiers eliminate powerful automation tools like WP All Import or Page Generator Pro that enable programmatic content creation on self-hosted sites.

Rate limiting presents another crucial difference. Self-hosted WordPress allows administrators to set custom rate limits based on server capacity, while WordPress.com enforces undocumented rate limits across all plans. GitHub issue #45444 in Automattic's repository confirms these limits exist without publishing specific numbers, forcing developers to implement conservative client-side throttling without clear guidelines.

## Viable workarounds for automated page creation

Third-party automation tools offer limited solutions for WordPress.com page creation constraints. **Zapier's official WordPress.com integration supports post creation but notably lacks a "Create Page" action**, requiring users to create posts then manually convert them or use custom post types as intermediaries. This workflow proves cumbersome for bulk operations but remains viable for small-scale automation under 50 pages.

Business and Commerce plan users can leverage their Atomic site capabilities more effectively. These plans support direct plugin installation, enabling tools like FormidablePro to create pages from form submissions or All-in-One WP Migration for bulk content imports. However, these solutions still pale compared to self-hosted capabilities where plugins like Page Generator Pro can create unlimited pages programmatically.

The most effective workaround involves properly implementing WordPress.com's API with correct authentication. Commerce plan users should register applications at developer.wordpress.com, obtain OAuth2 credentials, then use the Credentials Direct Token Exchange to convert Application Passwords to bearer tokens. This approach provides full API access within platform constraints, though the 100-item response limit and undocumented rate limits remain.

Migration to self-hosted WordPress represents the ultimate solution for users requiring unrestricted API access. The process proves straightforward using export tools, with hosting costs of $50-200 annually providing full functionality at a fraction of VIP pricing. This path suits organizations needing bulk page creation, custom integrations, or API-driven content management beyond WordPress.com's limitations.

## Conclusion

WordPress.com's API limitations for page creation primarily affect users on plans below Business tier, though authentication complexity and endpoint differences cause issues across all plans. Commerce plan users possess full API capabilities but must navigate WordPress.com's unique authentication requirements and API structure that differs from standard WordPress installations. The platform's division between Public and Atomic sites creates a two-tier system where paying $25+ monthly unlocks functionality that comes standard with $5 monthly self-hosted solutions.

For users requiring automated page creation, three paths emerge: properly implement WordPress.com's OAuth2 authentication on Business/Commerce plans, accept limitations and use third-party tools like Zapier for small-scale automation, or migrate to self-hosted WordPress for complete API freedom. The choice depends on specific requirements, technical expertise, and whether WordPress.com's managed infrastructure justifies its premium pricing despite API constraints. Understanding these limitations enables informed decisions about platform selection and integration architecture.