"""Default site content, editable group definitions, icons and seed data.
Nothing here states company facts that were not supplied: contact details are blank
and legal text is clearly marked as placeholder."""

ICONS = {
    "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>',
    "code": '<path d="M8 8l-4 4 4 4M16 8l4 4-4 4M13.5 5l-3 14"/>',
    "server": '<rect x="3" y="4" width="18" height="6"/><rect x="3" y="14" width="18" height="6"/><path d="M7 7h.01M7 17h.01"/>',
    "network": '<circle cx="12" cy="5" r="2"/><circle cx="5" cy="19" r="2"/><circle cx="19" cy="19" r="2"/><path d="M12 7v5M12 12l-6 5M12 12l6 5"/>',
    "layout": '<rect x="3" y="4" width="18" height="16"/><path d="M3 9h18M9 9v11"/>',
    "refresh": '<path d="M20 11a8 8 0 0 0-14-4M4 4v4h4M4 13a8 8 0 0 0 14 4M20 20v-4h-4"/>',
    "compass": '<circle cx="12" cy="12" r="9"/><path d="M15.5 8.5l-2 5-5 2 2-5z"/>',
    "puzzle": '<path d="M4 8h4a2 2 0 1 1 4 0h4v4a2 2 0 1 1 0 4v4H4z"/>',
    "shield": '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/>',
    "layers": '<path d="M12 3l9 5-9 5-9-5zM3 13l9 5 9-5"/>',
    "headset": '<path d="M4 14v-2a8 8 0 0 1 16 0v2"/><rect x="3" y="14" width="4" height="6"/><rect x="17" y="14" width="4" height="6"/>',
    "check": '<path d="M5 12l4 4 10-10"/>',
    "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "mail": '<rect x="3" y="5" width="18" height="14"/><path d="M3 6l9 7 9-7"/>',
    "phone": '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a1 1 0 0 1-1 1A16 16 0 0 1 4 5a1 1 0 0 1 1-1z"/>',
    "pin": '<path d="M12 21s7-6 7-11a7 7 0 0 0-14 0c0 5 7 11 7 11z"/><circle cx="12" cy="10" r="2.5"/>',
    "chat": '<path d="M4 20l1.3-4A8 8 0 1 1 8 18.7z"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
}
SERVICE_ICONS = ["globe", "code", "server", "network", "layout", "refresh", "compass", "puzzle", "shield", "layers", "headset"]


def F(key, label, default="", type="text", help="", required=False, maxlen=None):
    return dict(key=key, label=label, default=default, type=type, help=help, required=required,
                maxlen=maxlen or (8000 if type in ("textarea", "lines") else 300))


NAV_DEFAULT = "Home|/\nAbout|/about/\nServices|/services/\nSolutions|/solutions/\nProjects|/projects/\nContact|/contact/"
PLACEHOLDER = "[Placeholder text - review with a qualified adviser and replace before launch.]"

PRIVACY = PLACEHOLDER + """

## Information we collect
When you use the contact form we collect the name, email address, phone number (optional), subject and message you provide. We also receive basic technical data such as your IP address when you submit a form, which we use to prevent abuse.

## How we use it
We use this information to respond to your enquiry and to keep the website secure. We do not sell personal information.

## Storage and security
Messages are stored in a protected database and are accessible only to authorised UUCC staff. We take reasonable technical measures to protect them.

## Your choices
You can ask us to access, correct or delete the information you sent us by contacting us using the details on the contact page.

## Changes
We may update this policy from time to time. The current version is always published on this page.

## Contact
For privacy questions, requests about your personal information, or questions about these website terms, contact UUCC at:

- General and company contact: argon@uucc.org.np
- Support: support@uucc.org.np"""

TERMS = PLACEHOLDER + """

## Use of this website
By using this website you agree to use it lawfully and not to interfere with its operation or security.

## Content
Unless stated otherwise, the text, design and graphics on this website belong to UUCC or its licensors. You may not copy or republish them without permission.

## Information accuracy
We aim to keep information accurate and current but provide it without warranty. Descriptions of services are general and do not form a binding offer.

## External links
This website may link to third-party sites. UUCC is not responsible for their content or practices.

## Changes
We may update these terms at any time. Continued use of the website means you accept the updated terms.

## Contact
For privacy questions, requests about your personal information, or questions about these website terms, contact UUCC at:

- General and company contact: argon@uucc.org.np
- Support: support@uucc.org.np"""

GROUPS = [
    ("general", "General and brand", [
        F("site_name", "Short name", "UUCC", required=True, maxlen=40),
        F("company_name", "Full company name", "Universal Utility & Computing Company", required=True),
        F("tagline", "Tagline", "Technology that connects ideas to possibilities."),
        F("meta_description", "Default meta description",
          "UUCC (Universal Utility & Computing Company) delivers practical software development, IT infrastructure, network solutions and digital services.",
          "textarea", "Used when a page has no SEO description of its own. Keep under 160 characters.", maxlen=300),
        F("gsc_verification", "Google Search Console verification",
          help="Paste only the content value of Google's HTML-tag verification meta tag."),
    ]),
    ("home", "Homepage", [
        F("hero_title", "Hero headline", "Technology That Connects Ideas to Possibilities.", required=True),
        F("hero_text", "Hero description",
          "UUCC is a technology and digital solutions company delivering practical software, digital infrastructure and IT services, built to be dependable today and ready to grow tomorrow.",
          "textarea", required=True),
        F("hero_cta1", "Primary button label", "Explore Our Services", required=True),
        F("hero_cta2", "Secondary button label", "Contact Us", required=True),
        F("services_title", "Services heading", "Eight ways we put technology to work"),
        F("services_intro", "Services intro",
          "From a first website to the network behind it, our services are designed to work together or stand alone.", "textarea"),
        F("why_title", "Why choose heading", "Why organisations choose UUCC"),
        F("why_items", "Why choose items", "Practical solutions|We start with the problem to be solved and choose technology that fits it, not the other way round.\nReliable technology|Proven tools, careful engineering and sensible testing, so systems behave predictably.\nUser-focused design|Interfaces and workflows shaped around the people who use them every day.\nScalable systems|Architecture that can grow with your organisation without being rebuilt from scratch.\nLong-term support|Documentation, maintenance and a continuing relationship after launch.",
          "lines", "One per line: Title|Description"),
        F("projects_title", "Projects heading", "Selected work"),
        F("projects_intro", "Projects intro", "A look at what we have built and the technology behind it.", "textarea"),
        F("contact_title", "Contact heading", "Start a conversation"),
        F("contact_intro", "Contact intro", "Tell us what you are trying to achieve. We will reply with practical next steps.", "textarea"),
        F("show_projects_home", "Show projects on homepage", "1", "bool"),
    ]),
    ("about", "About, mission and values", [
        F("about_intro", "Company introduction",
          "UUCC is a technology and digital solutions company. We design, build and support software, websites, networks and IT infrastructure for organisations that need technology to work reliably.\n\nWe combine engineering discipline with careful design, and we prefer clear, maintainable solutions over complexity for its own sake.",
          "textarea", "Draft copy. Edit it to describe the company accurately (founding story, team, location).", required=True),
        F("mission", "Mission", "To deliver practical, dependable technology that helps organisations work better and grow with confidence.", "textarea"),
        F("vision", "Vision", "To be a trusted technology partner known for dependable engineering, thoughtful design and long-term support.", "textarea"),
        F("values", "Core values", "Practicality|Technology should solve a real problem.\nReliability|We build things that keep working.\nClarity|Plain language, honest estimates, clear ownership.\nCraft|Details matter, in code and in design.\nAccountability|We stand behind what we deliver.",
          "lines", "One per line: Title|Description"),
    ]),
    ("solutions", "Solutions page", [
        F("solutions_intro", "Intro",
          "Solutions combine several services around a business need. These are the areas we most often help with.", "textarea"),
        F("solutions_items", "Solutions", "Business websites and portals|Fast, accessible websites with content you can manage yourself.\nInternal business systems|Custom tools for records, workflows, approvals and reporting.\nOffice IT and connectivity|Workstations, servers, cabling and Wi-Fi planned as one dependable system.\nProcess digitisation|Moving paper and spreadsheet processes into reliable digital workflows.\nOnline service platforms|Customer-facing platforms for accounts, bookings, payments and support.\nOngoing technical support|Maintenance, updates and a point of contact after launch.",
          "lines", "One per line: Title|Description"),
    ]),
    ("contact", "Contact and social", [
        F("contact_email", "Public email", type="email", help="Shown on the site. Leave blank to hide."),
        F("contact_notify_email", "Notification email", type="email", help="Where new form messages are emailed (needs SMTP env vars). Defaults to the public email."),
        F("contact_phone", "Phone", help="Leave blank to hide."),
        F("contact_whatsapp", "WhatsApp number", help="Digits with country code, e.g. 97798XXXXXXXX. Enables the WhatsApp button."),
        F("contact_address", "Address", type="textarea", help="Leave blank to hide."),
        F("contact_hours", "Business hours"),
        F("social_facebook", "Facebook URL", type="url"),
        F("social_linkedin", "LinkedIn URL", type="url"),
        F("social_github", "GitHub URL", type="url"),
        F("social_x", "X (Twitter) URL", type="url"),
    ]),
    ("nav", "Navigation and footer", [
        F("nav_items", "Navigation links", NAV_DEFAULT, "lines", "One per line: Label|/path/ (full https:// links also work)"),
        F("nav_cta_label", "Header button label", "Get in Touch", required=True),
        F("nav_cta_url", "Header button link", "/contact/", required=True),
        F("footer_about", "Footer description", "Practical technology services, digital infrastructure and software.", "textarea"),
        F("footer_links", "Footer legal links", "Privacy Policy|/privacy-policy/\nTerms of Use|/terms/", "lines"),
        F("footer_copyright", "Copyright line", "© {year} UUCC, Universal Utility & Computing Company. All rights reserved.", help="{year} is replaced automatically."),
    ]),
    ("legal", "Privacy and terms", [
        F("privacy_body", "Privacy policy text", PRIVACY, "textarea", "Blank line = new paragraph. Start a line with '## ' for a heading."),
        F("terms_body", "Terms text", TERMS, "textarea"),
    ]),
]

DEFAULTS = {f["key"]: f["default"] for _, _, fs in GROUPS for f in fs}
BOOLS = {f["key"] for _, _, fs in GROUPS for f in fs if f["type"] == "bool"}

SEO_PAGES = [("home", "Home"), ("about", "About"), ("services", "Services"), ("solutions", "Solutions"),
             ("projects", "Projects"), ("contact", "Contact")]

SERVICES = [
    ("website-development", "Website Development", "globe",
     "Fast, accessible, search-friendly websites that you can update without a developer.",
     "We build websites that load quickly, read well on every screen and are structured for search engines. Each site includes an editing interface so your team can keep content current.",
     "Corporate and informational websites\nContent management you control\nSearch-engine-friendly structure\nPerformance and accessibility checks\nHosting and deployment guidance"),
    ("software-development", "Software Development", "code",
     "Custom applications built around the way your organisation actually works.",
     "From internal tools to customer-facing platforms, we design and build software that is secure, documented and maintainable.",
     "Web applications and APIs\nDatabase design\nAuthentication and access control\nTesting and documentation\nIntegration with existing systems"),
    ("it-infrastructure", "IT Infrastructure", "server",
     "Servers, workstations and cloud services planned as one reliable environment.",
     "We plan, deploy and document the hardware and services your people depend on, with attention to backup, security and ease of maintenance.",
     "Server and workstation setup\nCloud and hosting architecture\nBackup and recovery planning\nSecurity hardening\nAsset and configuration documentation"),
    ("network-solutions", "Network Solutions", "network",
     "Wired and wireless networks designed for coverage, security and growth.",
     "A good network is invisible when it works. We design structured cabling, Wi-Fi and secure connectivity that suit the building and the way it is used.",
     "Network planning and design\nStructured cabling\nWi-Fi coverage design\nFirewall and access policies\nMonitoring and troubleshooting"),
    ("ui-ux-design", "UI/UX Design", "layout",
     "Interfaces that are clear to use and consistent to maintain.",
     "We research how people work, then design flows, interfaces and design systems that make tasks simpler and reduce support requests.",
     "User research and workflow mapping\nWireframes and prototypes\nVisual design and design systems\nAccessibility review\nDeveloper-ready handoff"),
    ("digital-transformation", "Digital Transformation", "refresh",
     "Moving manual, paper-based processes onto dependable digital foundations.",
     "We help organisations identify which processes will benefit most from digitisation, then introduce change in manageable stages.",
     "Process review and prioritisation\nWorkflow automation\nData migration\nStaff onboarding material\nStaged rollout planning"),
    ("technology-consulting", "Technology Consulting", "compass",
     "Independent advice on technology choices, architecture and priorities.",
     "When a decision is hard to reverse, a second opinion is worth having. We review options honestly and explain trade-offs in plain language.",
     "Technology roadmaps\nArchitecture and vendor reviews\nSecurity and risk assessment\nBudget and effort estimation\nProject oversight"),
    ("custom-digital-solutions", "Custom Digital Solutions", "puzzle",
     "Tailored solutions for needs that off-the-shelf products do not meet.",
     "If your requirement does not fit a standard product, we scope it, prototype it and deliver it in clear stages.",
     "Requirement discovery\nPrototyping\nIncremental delivery\nHandover and training\nOngoing improvement"),
]
