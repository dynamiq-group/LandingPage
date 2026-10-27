/**
 * DynamIQ — central website content.
 *
 * Almost everything a visitor reads lives in this file, so you can update
 * business details, copy, services, FAQs, founders and projects without
 * touching components. Search for "TODO" to find details to replace before launch.
 * Projects and contact details below are placeholders (marked "Sample" / TODO).
 */

export type ServiceId = "erp" | "platform" | "mobile" | "web";

export const site = {
  name: "DynamIQ",
  tagline: "Ideating future",
  description:
    "DynamIQ designs and builds custom business systems, online platforms, mobile apps and websites around the way your team really works.",
  // The public domain is set with NEXT_PUBLIC_SITE_URL (see .env.example).
  locale: "en_IN",
  location: "Pune, India", // TODO: real city
  founded: "2024", // TODO
};

export const contact = {
  email: "hello@dynamiq.example", // TODO: real inbox
  phone: "+91 98765 43210", // TODO: real number (dummy)
  address: "Studio 4, Placeholder Tech Park, Pune 411001", // TODO: real address (dummy)
  whatsapp: {
    // International format, digits only (country code first, no + or spaces).
    number: "919876543210", // TODO: WhatsApp number (dummy)
    display: "+91 98765 43210", // TODO
    prefill: "Hi DynamIQ, I'd like to talk about a project.",
  },
  responseTime: "within one business day", // TODO: confirm you can keep this promise
  socials: [
    // Remove any you don't use. `platform` picks the icon.
    { platform: "linkedin", label: "LinkedIn", href: "https://www.linkedin.com/company/your-page" }, // TODO
    { platform: "instagram", label: "Instagram", href: "https://www.instagram.com/your-handle" }, // TODO
    { platform: "x", label: "X", href: "https://x.com/your-handle" }, // TODO
    { platform: "github", label: "GitHub", href: "https://github.com/your-org" }, // TODO
  ] as const,
};

export const nav = [
  { label: "Home", href: "/" },
  { label: "Services", href: "/services" },
  { label: "Work", href: "/work" },
  { label: "About", href: "/about" },
  { label: "Contact", href: "/contact" },
];

/* ------------------------------------------------------------------ */
/* Homepage                                                            */
/* ------------------------------------------------------------------ */

export const hero = {
  eyebrow: "Business systems · Platforms · Apps · Websites",
  headline: ["Ideas, engineered", "into everyday", "software"], // last line gets the accent + full stop
  copy: "DynamIQ is a product studio for growing teams. We design the systems, platforms, apps and websites that let you stop improvising and start scaling, with one crew from the first sketch to long-term support.",
  primaryCta: { label: "Let's talk", href: "/contact" },
  secondaryCta: { label: "See sample work", href: "/work" },
  chips: ["Founder-led studio", "Fixed-price proposals"],
  // Shapes the hero particles cycle through. `id` picks the generator in HeroParticles.
  shapes: [
    { id: "mark", label: "DynamIQ" },
    { id: "dashboard", label: "Business system" },
    { id: "phone", label: "Mobile app" },
    { id: "browser", label: "Website" },
  ],
};

export const statement = {
  eyebrow: "Who we are",
  // Words wrapped in *asterisks* get the accent colour.
  text: "Every growing business hits the same wall: the *workarounds* start running the company. We sit with your team, learn the shortcuts and the headaches, and build *software that fits* the way you already win.",
  link: { label: "More about DynamIQ", href: "/about" },
};

export const segments = {
  eyebrow: "Who we build for",
  title: ["Pick your", "starting point"],
  lead: "A quick look at the teams we usually work with, and how a normal week changes for them. Tap one to explore, or let the stories run.",
  link: { label: "See every use case", href: "/services" },
  items: [
    {
      id: "customers",
      title: "Retail & hospitality",
      oneLiner: "Guests who come back on their own",
      icon: "smile",
      story: {
        panelTitle: "Customer experience",
        panelLead: "Bookings, reminders and follow-ups that run on their own, so customers keep coming back.",
        tag: "Customer journey",
        card: { title: "Consultation", meta: "Thu · 11:30 AM", badge: "Booked online" },
        toast: { title: "Reminder sent", meta: "Tomorrow, 11:30 AM" },
        steps: ["Book online", "Get updates", "Quick service", "Come back"],
        outcome: "More repeat visits, fewer no-shows",
      },
    },
    {
      id: "services",
      title: "Studios & clinics",
      oneLiner: "A calm front desk, even on busy days",
      icon: "store",
      story: {
        panelTitle: "Front desk, sorted",
        panelLead: "Studios, clinics, salons and agencies: one desk for schedules, members, quotes and payments.",
        tag: "Front desk",
        card: { title: "Member · Silver", meta: "Neha K. · 1,240 pts", badge: "Renewed" },
        toast: { title: "Quote #D-0217", meta: "₹ 4,800 · Paid" },
        steps: ["Schedule", "Members", "Invoices", "Reminders"],
        outcome: "Less admin, faster payments",
      },
    },
    {
      id: "factories",
      title: "Makers & distributors",
      oneLiner: "Know where every order is, right now",
      icon: "factory",
      story: {
        panelTitle: "Operations in one view",
        panelLead: "Orders, stock, production and dispatch tracked live, not in five different files.",
        tag: "Operations",
        card: { title: "Order #4471", meta: "320 units · Line B", badge: "In production" },
        toast: { title: "Low stock alert", meta: "Steel sheet · 12 left" },
        steps: ["Order", "Produce", "Check", "Dispatch"],
        outcome: "Fewer errors, real-time numbers",
      },
    },
    {
      id: "founders",
      title: "New ventures",
      oneLiner: "Ship version one, then learn fast",
      icon: "rocket",
      story: {
        panelTitle: "Idea to launch",
        panelLead: "We help shape the idea, build the first version and get it into real users' hands.",
        tag: "Product launch",
        card: { title: "MVP · v0.9", meta: "Beta users · 86", badge: "Live" },
        toast: { title: "New sign-up", meta: "via mobile app" },
        steps: ["Shape", "Prototype", "Build", "Launch"],
        outcome: "A product in market, not a slide deck",
      },
    },
  ],
};

export const servicesSection = {
  eyebrow: "Our services",
  title: ["What we", "make"],
  lead: "Back-office tools, customer portals, phone apps and the website that introduces it all. Mix them, or start with the one that hurts most.",
};

export const whyUs = {
  eyebrow: "Why DynamIQ",
  title: ["Why teams", "stay with us"],
  lead: "Most of our clients come back for a second project. Here's what they tell us makes the difference.",
  steps: [
    { n: "01", title: "You talk to the builders", text: "No account managers in the middle. The people writing your software are on every call." },
    { n: "02", title: "Small, visible steps", text: "Something working to try every couple of weeks, so surprises show up early and cheaply." },
    { n: "03", title: "Yours to keep", text: "Code, data and accounts in your name, with documentation any developer can follow." },
  ],
};

export const industries = {
  eyebrow: "Industries",
  title: ["Industries", "outgrowing their", "workarounds"],
  items: [
    { title: "Manufacturing", pain: "Production status lives in someone's head", icon: "factory" },
    { title: "Fitness & wellness", pain: "Members ask the same question every day", icon: "dumbbell" },
    { title: "Retail & e-commerce", pain: "Online and in-store stock never agree", icon: "cart" },
    { title: "Small businesses", pain: "Friday afternoons lost to paperwork", icon: "store" },
    { title: "Professional services", pain: "Deadlines tracked on sticky notes", icon: "briefcase" },
    { title: "Startups & platforms", pain: "Ready for real users", icon: "rocket", highlight: true },
  ],
};

export const marquee = ["Built to fit", "Quality first", "Made for growth", "Here after launch"];

export const coverage = {
  eyebrow: "Where we work",
  title: ["One studio,", "clients across", "the map"],
  copy: "We work from Pune and collaborate online by default: shared boards, weekly demos and a call whenever you need one. Distance rarely matters; clear communication does.", // TODO: real location
  cities: ["Mumbai", "Pune", "Bengaluru", "Delhi NCR", "Hyderabad", "Chennai", "Ahmedabad", "Kolkata", "Jaipur", "Kochi"],
  link: { label: "Start a project", href: "/contact" },
  // Positions on the dot map, in percent of its width/height. Dummy layout.
  points: [
    { name: "Pune", x: 31, y: 62, hq: true },
    { name: "Mumbai", x: 26, y: 57 },
    { name: "Ahmedabad", x: 25, y: 42 },
    { name: "Jaipur", x: 34, y: 30 },
    { name: "Delhi NCR", x: 41, y: 22 },
    { name: "Kolkata", x: 74, y: 44 },
    { name: "Hyderabad", x: 44, y: 66 },
    { name: "Bengaluru", x: 41, y: 81 },
    { name: "Chennai", x: 51, y: 81 },
    { name: "Kochi", x: 36, y: 92 },
  ],
};

export const homeFaq = {
  eyebrow: "Questions we hear",
  title: ["Good questions,", "plain", "answers"],
  note: "Something we didn't cover? Send us a message and we'll reply within a working day.",
};

export const cta = {
  eyebrow: "Let's talk",
  title: ["Ready to retire", "the spreadsheet", "for good?"],
};

/**
 * Old scroll-driven intro (components/IntroStory.tsx). No longer on the homepage:
 * the brush intro now autoplays in components/BrandIntro.tsx. Kept for reference.
 */
export const introStory = {
  scrollHint: "Scroll",
  scenes: [
    { kicker: "01 — Think", line: "Every project starts with the problem, not the technology.", tone: "ink" },
    { kicker: "02 — Build", line: "We design and ship the solution with you, step by step.", tone: "plum" },
    { kicker: "03 — Grow", line: "Then we help it grow, and you own everything we build.", tone: "crimson" },
  ],
} as const;

/* ------------------------------------------------------------------ */
/* Services                                                            */
/* ------------------------------------------------------------------ */

export type Service = {
  id: ServiceId;
  name: string;
  short: string;
  problem: string; // the business problem, in the client's words
  summary: string;
  bullets: string[]; // homepage accordion
  mock: "dashboard" | "platform" | "phone" | "sites";
  tags: string[];
  intro: string;
  problems: string[];
  deliverables: { title: string; detail: string }[];
  approach: { title: string; detail: string }[];
  benefits: string[];
};

export const services: Service[] = [
  {
    id: "erp",
    name: "Business & ERP Systems",
    short: "Business & ERP",
    problem: "Your operations live in spreadsheets nobody fully trusts.",
    summary: "The system your daily operations run on: orders, stock, staff, billing and reports in one place.",
    bullets: ["Your rules, approvals and roles", "Data typed once, used everywhere", "Dashboards your managers will open", "Grows module by module"],
    mock: "dashboard",
    tags: ["Inventory", "Orders & billing", "Staff & roles", "Reports"],
    intro:
      "An ERP should feel like it was written for your company, because it was. We map how work moves between people and departments, then build the system that removes the retyping and chasing.",
    problems: [
      "The same data is entered into three different sheets.",
      "Nobody knows today's stock or order status without phoning someone.",
      "Month-end reports take days to put together by hand.",
      "Approvals happen in chat threads and get lost.",
    ],
    deliverables: [
      { title: "Operations dashboard", detail: "Live numbers for orders, stock and delivery, readable at a glance." },
      { title: "Inventory & production", detail: "Stock levels, movements and production stages tracked as they happen." },
      { title: "Quotes, invoices & payments", detail: "Documents generated from the data you already have, with payment status." },
      { title: "Roles & permissions", detail: "Each team sees and edits exactly what it needs, with a full audit trail." },
    ],
    approach: [
      { title: "Walk the floor", detail: "On-site or online, we follow your real process end to end." },
      { title: "Design the flow", detail: "Screens and rules agreed with the people who will use them." },
      { title: "Build in stages", detail: "Working modules you can test every couple of weeks." },
      { title: "Roll out & support", detail: "Data migration, training and ongoing improvements." },
    ],
    benefits: ["One source of truth", "Hours of admin saved weekly", "Decisions on live numbers"],
  },
  {
    id: "platform",
    name: "Online Platforms",
    short: "Online platforms",
    problem: "Customers and partners still email you to get things done.",
    summary: "Portals and marketplaces where customers, members or partners serve themselves online.",
    bullets: ["Self-service for customers and partners", "Checkout, subscriptions and receipts", "A back office your team can run", "Plays well with your current tools"],
    mock: "platform",
    tags: ["Portals", "Marketplaces", "Booking", "Payments"],
    intro:
      "A good platform takes a whole category of phone calls and emails off your team. We design it around what your users need to do, then build it to handle real traffic and real payments.",
    problems: [
      "Customers can't check status or book without contacting you.",
      "Partners send orders by email that someone retypes.",
      "Payments are chased manually.",
      "Your current tools don't talk to each other.",
    ],
    deliverables: [
      { title: "Customer portal", detail: "Accounts, history, documents and self-service requests." },
      { title: "Booking & scheduling", detail: "Live availability, confirmations and automatic reminders." },
      { title: "Payments", detail: "Online checkout, subscriptions and receipts through your gateway." },
      { title: "Admin panel", detail: "Manage users, content and requests without a developer." },
    ],
    approach: [
      { title: "Map the users", detail: "Who logs in, what they need, and what they do today instead." },
      { title: "Prototype", detail: "Clickable screens tested with real users before build." },
      { title: "Build & integrate", detail: "Connected to payments, email and your existing systems." },
      { title: "Launch & grow", detail: "Monitoring, analytics and improvements after go-live." },
    ],
    benefits: ["Fewer calls and emails", "Payments collected on time", "Available around the clock"],
  },
  {
    id: "mobile",
    name: "Mobile Applications",
    short: "Mobile apps",
    problem: "Your customers live on their phones and you aren't there.",
    summary: "iOS and Android apps that put your service, loyalty programme or field tools in people's pockets.",
    bullets: ["One codebase, both app stores", "Nudges that bring people back", "Works on patchy connections", "Shares data with your back office"],
    mock: "phone",
    tags: ["iOS", "Android", "Notifications", "Loyalty"],
    intro:
      "An app earns its place on a home screen by being fast and genuinely useful. We focus on the two or three things your users will do every week and make those effortless.",
    problems: [
      "Customers forget you between visits.",
      "Field staff report back on paper or by phone.",
      "Loyalty runs on stamp cards.",
      "Your website is awkward to use on a phone.",
    ],
    deliverables: [
      { title: "Customer app", detail: "Bookings, orders, loyalty points and offers in one place." },
      { title: "Field staff app", detail: "Jobs, check-ins, photos and signatures, even with weak signal." },
      { title: "Notifications", detail: "Timely reminders and updates that bring people back." },
      { title: "Store release", detail: "App Store and Play Store setup, review and launch." },
    ],
    approach: [
      { title: "Pick the core actions", detail: "The few things users will do most, designed first." },
      { title: "Design & test", detail: "Interactive prototypes on real phones." },
      { title: "Build", detail: "One codebase for iOS and Android, wired to your backend." },
      { title: "Release & iterate", detail: "Store launch, crash monitoring and regular updates." },
    ],
    benefits: ["Closer to your customers", "Faster work in the field", "A direct channel you own"],
  },
  {
    id: "web",
    name: "Website Design",
    short: "Website design",
    problem: "Your website doesn't explain what you do or bring in enquiries.",
    summary: "Fast, clear company websites that explain what you do and turn visitors into conversations.",
    bullets: ["A look made for your brand", "Loads fast on any phone", "Structured so search engines get it", "Edit text and photos yourself"],
    mock: "sites",
    tags: ["Company sites", "Landing pages", "SEO", "CMS"],
    intro:
      "Your website is often the first meeting with a customer. We write and design it so a visitor understands what you offer in seconds and knows exactly how to reach you.",
    problems: [
      "Visitors leave because the site is slow or confusing.",
      "It looks broken on phones.",
      "You don't show up when people search for your service.",
      "Every small change needs a developer.",
    ],
    deliverables: [
      { title: "Company website", detail: "Clear pages for services, work, about and contact." },
      { title: "Landing pages", detail: "Focused pages for campaigns and launches." },
      { title: "Search groundwork", detail: "Clean structure, metadata and speed for search engines." },
      { title: "Content editing", detail: "A simple way for your team to update text and images." },
    ],
    approach: [
      { title: "Message first", detail: "What you do, for whom, and the one action you want." },
      { title: "Design", detail: "A visual direction made for your brand." },
      { title: "Build", detail: "Fast, accessible pages that work on every screen." },
      { title: "Launch", detail: "Analytics, search setup and a hand-over walkthrough." },
    ],
    benefits: ["More enquiries", "A brand that looks the part", "Found by the right people"],
  },
];

export const examples = [
  {
    id: "assistant",
    service: "platform" as ServiceId,
    title: "Customer self-service portal",
    pitch: "Customers check orders, download invoices and raise requests themselves, so your team stops answering the same questions.",
    involves: ["Accounts and order history", "Hand-off to your team when needed", "Admin view for requests"],
    stack: ["Next.js", "PostgreSQL", "Email notifications"],
  },
  {
    id: "booking",
    service: "mobile" as ServiceId,
    title: "Booking & loyalty app",
    pitch: "Clients pick a slot, pay a deposit, collect points and get reminders. Your calendar updates itself.",
    involves: ["Live availability per staff member", "Payments and reminders", "Points and rewards"],
    stack: ["React Native", "Node.js", "Payment gateway"],
  },
  {
    id: "seo-site",
    service: "web" as ServiceId,
    title: "Company website",
    pitch: "A fast site with clear service pages and a contact flow that captures enquiries.",
    involves: ["Message-led page structure", "Search groundwork", "Editable content"],
    stack: ["Next.js", "Headless CMS", "Analytics"],
  },
];

export const process = [
  { name: "Discover", detail: "A working session to map what happens today, who does it, and where time leaks.", output: "A shared problem map" },
  { name: "Shape", detail: "Scope, screens and a fixed proposal you can say yes or no to.", output: "Written proposal" },
  { name: "Build", detail: "Two-week cycles with something new to click through at the end of each.", output: "Working software, reviewed with you" },
  { name: "Run", detail: "Go-live, training, monitoring and a steady list of improvements.", output: "A system that keeps up" },
];

export const faqs = [
  {
    q: "How long until we see something working?",
    a: "Usually within the first two to three weeks. We build in short cycles and demo real screens, not slides.",
  },
  {
    q: "We're not technical. Is that a problem?",
    a: "Not at all. You bring the knowledge of your business; we translate it. Every decision is explained in plain language.",
  },
  {
    q: "Can you work with the tools we already use?",
    a: "Often, yes. Accounting software, payment gateways, messaging and spreadsheets can usually be connected or imported rather than replaced.",
  },
  {
    q: "What happens to our existing data?",
    a: "We plan the migration with you, clean it up on the way in, and run old and new side by side until you're confident.",
  },
  {
    q: "How is pricing worked out?",
    a: "After a discovery session we send a written proposal with a fixed scope, price and timeline. No surprises later.",
  },
  {
    q: "Will I own what you build?",
    a: "Yes. The code, data and accounts are yours, documented so any developer can pick them up.",
  },
];

export const closingCta = {
  headline: ["Have an idea?", "Let’s turn it into something useful."],
  copy: "Tell us what you're trying to fix or build. We'll reply with honest next steps, even if that means a smaller project than you expected.",
};

export const about = {
  headline: "A small team that builds things properly.",
  intro:
    "DynamIQ is a founder-led studio. You work directly with the people designing and building your product, not with an account manager relaying messages.",
  mission:
    "Give growing businesses software that fits them: systems that remove busywork, platforms that serve customers, and apps and websites people enjoy using.",
  principles: [
    { title: "Practical engineering", detail: "We pick the simplest approach that will hold up, and tell you when you don't need something." },
    { title: "Clear communication", detail: "Plain-language updates, no jargon walls, and a straight answer when something will take longer." },
    { title: "You own the result", detail: "Your code, your accounts, your data. Documented so anyone can pick it up." },
    { title: "We stick around", detail: "Launch is the start. We measure what happens next and keep improving it with you." },
  ],
  founders: [
    {
      name: "Pankaj Walture", // TODO: confirm
      role: "Founder", // TODO
      bio: "", // TODO: 2–3 sentences on your background and focus. Empty fields show as draft in development.
      photo: "", // TODO: e.g. "/team/pankaj.jpg" placed in /public/team
      linkedin: "", // TODO
    },
    // Add more founders by copying the object above.
  ],
};

export const budgetRanges = [
  // TODO: adjust currency and ranges to how you price
  "Under ₹50,000",
  "₹50,000 – ₹2,00,000",
  "₹2,00,000 – ₹5,00,000",
  "₹5,00,000+",
  "Not sure yet",
];

export const serviceOptions = [
  { value: "erp", label: "Business / ERP system" },
  { value: "platform", label: "Online platform" },
  { value: "mobile", label: "Mobile app" },
  { value: "web", label: "Website" },
  { value: "multiple", label: "More than one, or not sure" },
] as const;

/* ------------------------------------------------------------------ */
/* Work / case studies                                                 */
/* ------------------------------------------------------------------ */

export type Project = {
  slug: string;
  status: "draft" | "published";
  featured?: boolean;
  sample?: boolean; // placeholder project, labelled "Sample" on the site
  category: ServiceId;
  title: string;
  client: string; // "Confidential client" is fine if you can't name them
  summary: string;
  challenge: string;
  approach: string;
  solution: string;
  technology: string[];
  results: string[]; // only real, verifiable outcomes
  image?: string; // e.g. "/work/project-cover.jpg" in /public/work
  // Homepage masonry
  tag: string;
  layout: "phones" | "screen" | "grid";
};

/**
 * A project is shown on the live site only when status is "published" AND
 * every required field is filled in. In development, incomplete projects
 * appear with a DRAFT label so you can see what's left.
 * TODO: these four are SAMPLE projects. Replace them with real work before launch.
 */
export const projects: Project[] = [
  {
    slug: "pulse-fitness-app",
    status: "published",
    featured: true,
    sample: true,
    category: "mobile",
    tag: "Platform & app",
    layout: "phones",
    title: "Pulse Fitness",
    client: "Sample project",
    summary: "Gym membership system with a member app",
    challenge: "Sample: class bookings and memberships were handled over chat and on paper registers.",
    approach: "Sample: we mapped the front-desk routine and designed around the three things members do most.",
    solution: "Sample: a member app for bookings and points, plus an admin system for staff.",
    technology: ["React Native", "Next.js", "PostgreSQL"],
    results: ["Sample outcome: bookings moved fully online"],
  },
  {
    slug: "greenline-recycling-erp",
    status: "published",
    featured: true,
    sample: true,
    category: "erp",
    tag: "ERP system",
    layout: "screen",
    title: "Greenline Recycling",
    client: "Sample project",
    summary: "Operations ERP for a recycling plant",
    challenge: "Sample: weighbridge tickets, stock and dispatch were tracked in separate paper logs.",
    approach: "Sample: on-site visits to follow material from intake to dispatch.",
    solution: "Sample: one system for intake, stock, dispatch and invoicing with live reports.",
    technology: ["Next.js", "Node.js", "PostgreSQL"],
    results: ["Sample outcome: paper logs retired"],
  },
  {
    slug: "wanderly-travel-desk",
    status: "published",
    featured: true,
    sample: true,
    category: "platform",
    tag: "Online platform",
    layout: "screen",
    title: "Wanderly Tours",
    client: "Sample project",
    summary: "Itineraries, bookings and payments for a tour operator",
    challenge: "Sample: itineraries, traveller lists and payments lived in different spreadsheets.",
    approach: "Sample: we designed one flow from enquiry to final invoice.",
    solution: "Sample: a platform for trips, participants, quotes and accounting.",
    technology: ["Next.js", "PostgreSQL", "Payment gateway"],
    results: ["Sample outcome: one place for every trip"],
  },
  {
    slug: "company-websites",
    status: "published",
    featured: true,
    sample: true,
    category: "web",
    tag: "Website design",
    layout: "grid",
    title: "Brand sites collection",
    client: "Sample project",
    summary: "Four company sites for a bakery, a law firm, an architect and a logistics firm",
    challenge: "Sample: outdated sites that didn't explain the business or work on phones.",
    approach: "Sample: message-first structure, then a custom visual direction per brand.",
    solution: "Sample: fast, mobile-first sites with editable content.",
    technology: ["Next.js", "Headless CMS"],
    results: ["Sample outcome: clearer enquiries"],
  },
];
