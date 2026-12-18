"""Idempotent seed script for TeamUp Phase 1 (20 fake students, 3 hackathons)."""

from datetime import datetime, timezone

import bcrypt
from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from db import SessionLocal
from matching.normalize import normalize_skills
from models import Application, Hackathon, HackathonRole, Invite, Profile, ProfileAnswer, User

TEST_PIN = "1234"

# Deterministic interest keywords per role so seed users reflect realistic Ikigai love profiles.
ROLE_LOVE_KEYWORDS: dict[str, list[str]] = {
    "Frontend Developer": ["frontend", "user interfaces", "web apps", "prototyping"],
    "Backend Developer": ["backend", "apis", "databases", "system design"],
    "Full-Stack Developer": ["full stack", "web apps", "apis", "product building"],
    "ML Engineer": ["ml", "ai", "models", "data"],
    "AI Engineer": ["ai", "llm", "agents", "ml"],
    "AI / Computer Vision Engineer": ["ai", "computer vision", "opencv", "ml"],
    "Mobile App Developer": ["mobile apps", "cross-platform", "android", "user experience"],
    "UI/UX Designer": ["ui/ux", "figma", "design systems", "user research"],
    "Pitch & Product Lead": ["product strategy", "pitching", "storytelling", "campus life"],
    "Product & Pitch Lead": ["product strategy", "pitching", "fintech", "business modeling"],
}


def _derive_seed_keywords(student: dict) -> tuple[list[str], list[str]]:
    role_love = ROLE_LOVE_KEYWORDS.get(student["role_wanted"], ["hackathons", "teamwork"])
    top_skills = normalize_skills(student["skills"])[:2]
    love_keywords = normalize_skills([*role_love, *top_skills])[:10]
    good_at_keywords = normalize_skills([*student["skills"], *student["tools"][:2]])[:10]
    return love_keywords, good_at_keywords

SEED_STUDENTS = [
    {
        "name": "Aarav Demo",
        "phone": "+91 90000 00001",
        "college": "IIT Bombay",
        "skills": ["React", "TypeScript", "Tailwind CSS", "Next.js"],
        "tools": ["VS Code", "Git", "Vercel", "Figma"],
        "role_wanted": "Frontend Developer",
        "working_style": "Rapid prototyper",
        "availability": "Weekends + Evenings (20 hrs/wk)",
        "past_hackathons": 4,
        "github_url": "https://github.com/teamup-seed-01",
        "bio": "Loves turning rough wireframes into clean React interfaces under tight hackathon deadlines.",
    },
    {
        "name": "Diya Mock",
        "phone": "+91 90000 00002",
        "college": "NIT Surathkal",
        "skills": ["Python", "FastAPI", "PostgreSQL", "Docker"],
        "tools": ["VS Code", "Postman", "Docker", "Supabase"],
        "role_wanted": "Backend Developer",
        "working_style": "Structured planner & communicator",
        "availability": "Full 36-hour hackathon sprint",
        "past_hackathons": 5,
        "github_url": "https://github.com/teamup-seed-02",
        "bio": "Builds reliable REST APIs and clean database schemas so teams never stall during integration.",
    },
    {
        "name": "Rohan Sample",
        "phone": "+91 90000 00003",
        "college": "BITS Pilani",
        "skills": ["Python", "PyTorch", "LangChain", "scikit-learn"],
        "tools": ["Jupyter", "Git", "Weights & Biases", "Docker"],
        "role_wanted": "ML Engineer",
        "working_style": "Research-oriented experimenter",
        "availability": "Evenings after 6 PM",
        "past_hackathons": 3,
        "github_url": "https://github.com/teamup-seed-03",
        "bio": "Focuses on practical LLM workflows, embeddings, and fast baseline models that actually ship.",
    },
    {
        "name": "Ananya Test",
        "phone": "+91 90000 00004",
        "college": "VIT Vellore",
        "skills": ["Figma", "UI/UX", "Prototyping", "Design Systems"],
        "tools": ["Figma", "Framer", "Notion", "Linear"],
        "role_wanted": "UI/UX Designer",
        "working_style": "Design-first collaborator",
        "availability": "Flexible full-weekend",
        "past_hackathons": 6,
        "github_url": "https://github.com/teamup-seed-04",
        "bio": "Designs user flows, component kits, and crisp demo decks that make judges immediately get the product.",
    },
    {
        "name": "Kabir Seed",
        "phone": "+91 90000 00005",
        "college": "IIIT Hyderabad",
        "skills": ["Pitching", "Product Strategy", "Market Research", "Storytelling"],
        "tools": ["Notion", "Figma", "Google Slides", "Linear"],
        "role_wanted": "Pitch & Product Lead",
        "working_style": "Structured planner & communicator",
        "availability": "Weekends + Evenings (15 hrs/wk)",
        "past_hackathons": 7,
        "github_url": "https://github.com/teamup-seed-05",
        "bio": "Keeps scope tight, talks to mentors, and crafts sharp 3-minute pitches with live demo hooks.",
    },
    {
        "name": "Meera Demo",
        "phone": "+91 90000 00006",
        "college": "NIT Surathkal",
        "skills": ["Flutter", "Firebase", "Dart", "React Native"],
        "tools": ["Android Studio", "VS Code", "Firebase", "Git"],
        "role_wanted": "Mobile App Developer",
        "working_style": "Async nocturnal builder",
        "availability": "Night owl + Full weekend",
        "past_hackathons": 2,
        "github_url": "https://github.com/teamup-seed-06",
        "bio": "Ships cross-platform mobile builds quickly and enjoys wiring up realtime app experiences.",
    },
    {
        "name": "Vikram Mock",
        "phone": "+91 90000 00007",
        "college": "DTU Delhi",
        "skills": ["React", "Redux", "JavaScript", "Tailwind CSS"],
        "tools": ["VS Code", "Chrome DevTools", "Git", "Vercel"],
        "role_wanted": "Frontend Developer",
        "working_style": "Sprint-driven generalist",
        "availability": "Full 36-hour hackathon sprint",
        "past_hackathons": 1,
        "github_url": "https://github.com/teamup-seed-07",
        "bio": "First-year veteran of two college hackathons looking to build responsive dashboards fast.",
    },
    {
        "name": "Sneha Sample",
        "phone": "+91 90000 00008",
        "college": "IIT Bombay",
        "skills": ["Node.js", "Express", "PostgreSQL", "Redis"],
        "tools": ["VS Code", "Postman", "Docker", "Git"],
        "role_wanted": "Backend Developer",
        "working_style": "Deep-focus coder",
        "availability": "Weekends + Evenings (20 hrs/wk)",
        "past_hackathons": 4,
        "github_url": "https://github.com/teamup-seed-08",
        "bio": "Prefers clean service layers, solid error handling, and automated seed scripts.",
    },
    {
        "name": "Arjun Test",
        "phone": "+91 90000 00009",
        "college": "IIIT Hyderabad",
        "skills": ["Python", "OpenCV", "PyTorch", "FastAPI"],
        "tools": ["Jupyter", "Docker", "Git", "VS Code"],
        "role_wanted": "AI / Computer Vision Engineer",
        "working_style": "Research-oriented experimenter",
        "availability": "Flexible full-weekend",
        "past_hackathons": 5,
        "github_url": "https://github.com/teamup-seed-09",
        "bio": "Enjoys computer vision pipelines and wrapping ML inference cleanly behind HTTP endpoints.",
    },
    {
        "name": "Isha Seed",
        "phone": "+91 90000 00010",
        "college": "BITS Pilani",
        "skills": ["Figma", "User Research", "UI/UX", "Tailwind CSS"],
        "tools": ["Figma", "Notion", "Miro", "VS Code"],
        "role_wanted": "UI/UX Designer",
        "working_style": "Design-first collaborator",
        "availability": "Weekends + Evenings (15 hrs/wk)",
        "past_hackathons": 3,
        "github_url": "https://github.com/teamup-seed-10",
        "bio": "Bridges Figma prototypes and Tailwind components so handoff takes minutes, not hours.",
    },
    {
        "name": "Dev Demo",
        "phone": "+91 90000 00011",
        "college": "NIT Surathkal",
        "skills": ["React Native", "TypeScript", "Firebase", "Expo"],
        "tools": ["VS Code", "Expo Go", "Git", "Postman"],
        "role_wanted": "Mobile App Developer",
        "working_style": "Rapid prototyper",
        "availability": "Full 36-hour hackathon sprint",
        "past_hackathons": 2,
        "github_url": "https://github.com/teamup-seed-11",
        "bio": "Builds mobile MVPs with Expo and loves collaborating closely with backend engineers.",
    },
    {
        "name": "Nisha Mock",
        "phone": "+91 90000 00012",
        "college": "VIT Vellore",
        "skills": ["Pitching", "Business Modeling", "Storytelling", "SQL"],
        "tools": ["Notion", "Canva", "Google Sheets", "Linear"],
        "role_wanted": "Product & Pitch Lead",
        "working_style": "Structured planner & communicator",
        "availability": "Evenings after 6 PM",
        "past_hackathons": 4,
        "github_url": "https://github.com/teamup-seed-12",
        "bio": "Organizes team milestones, validates problem statements, and handles Q&A with judges.",
    },
    {
        "name": "Siddharth Sample",
        "phone": "+91 90000 00013",
        "college": "DTU Delhi",
        "skills": ["Next.js", "TypeScript", "React", "HTML/CSS"],
        "tools": ["VS Code", "Git", "Vercel", "Chrome DevTools"],
        "role_wanted": "Frontend Developer",
        "working_style": "Async nocturnal builder",
        "availability": "Night owl + Full weekend",
        "past_hackathons": 3,
        "github_url": "https://github.com/teamup-seed-13",
        "bio": "Focused on snappy UI interactions, accessible forms, and clean state management.",
    },
    {
        "name": "Pooja Test",
        "phone": "+91 90000 00014",
        "college": "IIT Bombay",
        "skills": ["Python", "FastAPI", "SQLAlchemy", "PostgreSQL"],
        "tools": ["PyCharm", "Docker", "Postman", "Git"],
        "role_wanted": "Backend Developer",
        "working_style": "Deep-focus coder",
        "availability": "Weekends + Evenings (20 hrs/wk)",
        "past_hackathons": 2,
        "github_url": "https://github.com/teamup-seed-14",
        "bio": "Enjoys data modeling, query tuning, and keeping backend deployments boring and reliable.",
    },
    {
        "name": "Karan Seed",
        "phone": "+91 90000 00015",
        "college": "NIT Surathkal",
        "skills": ["Python", "scikit-learn", "Pandas", "LangChain"],
        "tools": ["Jupyter", "VS Code", "Git", "Supabase"],
        "role_wanted": "ML Engineer",
        "working_style": "Sprint-driven generalist",
        "availability": "Full 36-hour hackathon sprint",
        "past_hackathons": 1,
        "github_url": "https://github.com/teamup-seed-15",
        "bio": "Comfortable cleaning messy datasets and building recommendation or scoring prototypes.",
    },
    {
        "name": "Tanvi Demo",
        "phone": "+91 90000 00016",
        "college": "BITS Pilani",
        "skills": ["Kotlin", "Android", "Firebase", "REST APIs"],
        "tools": ["Android Studio", "Git", "Postman", "Figma"],
        "role_wanted": "Mobile App Developer",
        "working_style": "Structured planner & communicator",
        "availability": "Flexible full-weekend",
        "past_hackathons": 3,
        "github_url": "https://github.com/teamup-seed-16",
        "bio": "Native Android builder who cares about offline resilience and smooth onboarding flows.",
    },
    {
        "name": "Rahul Mock",
        "phone": "+91 90000 00017",
        "college": "VIT Vellore",
        "skills": ["React", "Node.js", "Tailwind CSS", "PostgreSQL"],
        "tools": ["VS Code", "Git", "Docker", "Vercel"],
        "role_wanted": "Full-Stack Developer",
        "working_style": "Rapid prototyper",
        "availability": "Full 36-hour hackathon sprint",
        "past_hackathons": 5,
        "github_url": "https://github.com/teamup-seed-17",
        "bio": "Generalist who fills gaps between frontend state and backend APIs in crunch hours.",
    },
    {
        "name": "Zoya Sample",
        "phone": "+91 90000 00018",
        "college": "IIIT Hyderabad",
        "skills": ["Figma", "Prototyping", "UI/UX", "Framer"],
        "tools": ["Figma", "Framer", "Linear", "Notion"],
        "role_wanted": "UI/UX Designer",
        "working_style": "Design-first collaborator",
        "availability": "Weekends + Evenings (15 hrs/wk)",
        "past_hackathons": 0,
        "github_url": "https://github.com/teamup-seed-18",
        "bio": "First-time hackathon participant bringing strong visual hierarchy and interactive prototypes.",
    },
    {
        "name": "Nikhil Test",
        "phone": "+91 90000 00019",
        "college": "DTU Delhi",
        "skills": ["Python", "PyTorch", "LLM Fine-tuning", "FastAPI"],
        "tools": ["Jupyter", "Docker", "Hugging Face", "Git"],
        "role_wanted": "AI Engineer",
        "working_style": "Async nocturnal builder",
        "availability": "Night owl + Full weekend",
        "past_hackathons": 4,
        "github_url": "https://github.com/teamup-seed-19",
        "bio": "Experiments with retrieval pipelines, evaluation harnesses, and low-latency inference.",
    },
    {
        "name": "Riya Seed",
        "phone": "+91 90000 00020",
        "college": "NIT Surathkal",
        "skills": ["Pitching", "Product Strategy", "React", "Market Research"],
        "tools": ["Notion", "Figma", "VS Code", "Google Slides"],
        "role_wanted": "Pitch & Product Lead",
        "working_style": "Sprint-driven generalist",
        "availability": "Flexible full-weekend",
        "past_hackathons": 2,
        "github_url": "https://github.com/teamup-seed-20",
        "bio": "Helps teams scope a winnable MVP, polish copy, and deliver confident live demos.",
    },
]

SEED_HACKATHONS = [
    {
        "name": "Smart Campus AI Hack 2027",
        "deadline": datetime(2027, 2, 15, 18, 29, tzinfo=timezone.utc),
        "mode": "hybrid",
        "location": "IIT Bombay / Online",
        "team_size_min": 3,
        "team_size_max": 4,
        "open_to_all_colleges": True,
        "eligible_college": None,
        "description": "Build AI tools that solve everyday student workflows across academics, accessibility, and campus life.",
        "roles": [
            {"role_name": "ML Engineer", "skills_needed": ["Python", "PyTorch", "LangChain"], "count_needed": 1},
            {"role_name": "Backend Developer", "skills_needed": ["Python", "FastAPI", "PostgreSQL"], "count_needed": 1},
            {"role_name": "Frontend Developer", "skills_needed": ["React", "TypeScript", "Tailwind CSS"], "count_needed": 1},
            {"role_name": "UI/UX Designer", "skills_needed": ["Figma", "UI/UX", "Prototyping"], "count_needed": 1},
            {"role_name": "Pitch & Product Lead", "skills_needed": ["Pitching", "Product Strategy", "Storytelling"], "count_needed": 1},
        ],
    },
    {
        "name": "FinTech Blitz - NIT Surathkal",
        "deadline": datetime(2027, 1, 25, 18, 29, tzinfo=timezone.utc),
        "mode": "in-person",
        "location": "NIT Surathkal, Mangalore",
        "team_size_min": 2,
        "team_size_max": 4,
        "open_to_all_colleges": False,
        "eligible_college": "NIT Surathkal",
        "description": "36-hour campus sprint focused on student personal finance, campus micro-payments, and fraud detection.",
        "roles": [
            {"role_name": "Backend Developer", "skills_needed": ["Node.js", "PostgreSQL", "Docker"], "count_needed": 1},
            {"role_name": "Mobile App Developer", "skills_needed": ["Flutter", "Firebase", "React Native"], "count_needed": 1},
            {"role_name": "Frontend Developer", "skills_needed": ["React", "Tailwind CSS", "TypeScript"], "count_needed": 1},
            {"role_name": "Product & Pitch Lead", "skills_needed": ["Pitching", "Business Modeling", "Market Research"], "count_needed": 1},
        ],
    },
    {
        "name": "BuildForGood National Online Hack",
        "deadline": datetime(2027, 3, 10, 18, 29, tzinfo=timezone.utc),
        "mode": "online",
        "location": "Remote (Pan-India)",
        "team_size_min": 3,
        "team_size_max": 5,
        "open_to_all_colleges": True,
        "eligible_college": None,
        "description": "Pan-India virtual hackathon building civic tech, sustainability, and healthcare access prototypes.",
        "roles": [
            {"role_name": "Mobile App Developer", "skills_needed": ["React Native", "Kotlin", "Firebase"], "count_needed": 1},
            {"role_name": "Backend Developer", "skills_needed": ["Python", "FastAPI", "PostgreSQL"], "count_needed": 1},
            {"role_name": "AI / Data Engineer", "skills_needed": ["Python", "scikit-learn", "OpenCV"], "count_needed": 1},
            {"role_name": "UI/UX Designer", "skills_needed": ["Figma", "Design Systems", "User Research"], "count_needed": 1},
            {"role_name": "Frontend Developer", "skills_needed": ["Next.js", "React", "Tailwind CSS"], "count_needed": 1},
        ],
    },
]


def _hash_pin(pin: str) -> str:
    # Cost factor 10 keeps 20 seed inserts quick while generating valid per-user bcrypt hashes.
    return bcrypt.hashpw(pin.encode("utf-8"), bcrypt.gensalt(rounds=10)).decode("utf-8")


def _clear_seed_users(db: Session) -> int:
    seed_user_ids = list(db.scalars(select(User.id).where(User.is_seed.is_(True))))
    if not seed_user_ids:
        return 0

    # Delete child rows explicitly so cleanup works even outside ORM cascade.
    db.execute(
        delete(Invite).where(
            or_(
                Invite.from_user_id.in_(seed_user_ids),
                Invite.to_user_id.in_(seed_user_ids),
            )
        )
    )
    db.execute(delete(Application).where(Application.user_id.in_(seed_user_ids)))
    db.execute(delete(ProfileAnswer).where(ProfileAnswer.user_id.in_(seed_user_ids)))
    db.execute(delete(Profile).where(Profile.user_id.in_(seed_user_ids)))
    db.execute(delete(User).where(User.id.in_(seed_user_ids)))
    return len(seed_user_ids)


def _upsert_seed_hackathons(db: Session) -> tuple[int, int]:
    seed_names = [item["name"] for item in SEED_HACKATHONS]
    existing_by_name = {
        h.name: h
        for h in db.scalars(select(Hackathon).where(Hackathon.name.in_(seed_names)))
    }

    role_count = 0
    for item in SEED_HACKATHONS:
        existing = existing_by_name.get(item["name"])
        if existing is not None:
            has_real_refs = (
                db.scalar(
                    select(Application.id).where(Application.hackathon_id == existing.id).limit(1)
                )
                is not None
                or db.scalar(
                    select(Invite.id).where(Invite.hackathon_id == existing.id).limit(1)
                )
                is not None
            )
            if has_real_refs:
                # Preserve the existing hackathon row/ID if non-seed users already reference it.
                for field in (
                    "deadline",
                    "mode",
                    "location",
                    "team_size_min",
                    "team_size_max",
                    "open_to_all_colleges",
                    "eligible_college",
                    "description",
                ):
                    setattr(existing, field, item[field])
                db.execute(delete(HackathonRole).where(HackathonRole.hackathon_id == existing.id))
                hackathon = existing
            else:
                db.execute(delete(HackathonRole).where(HackathonRole.hackathon_id == existing.id))
                db.execute(delete(Hackathon).where(Hackathon.id == existing.id))
                hackathon = None
        else:
            hackathon = None

        if hackathon is None:
            hackathon = Hackathon(
                name=item["name"],
                deadline=item["deadline"],
                mode=item["mode"],
                location=item["location"],
                team_size_min=item["team_size_min"],
                team_size_max=item["team_size_max"],
                open_to_all_colleges=item["open_to_all_colleges"],
                eligible_college=item["eligible_college"],
                description=item["description"],
            )
            db.add(hackathon)
            db.flush()

        for role in item["roles"]:
            db.add(
                HackathonRole(
                    hackathon_id=hackathon.id,
                    role_name=role["role_name"],
                    skills_needed=role["skills_needed"],
                    count_needed=role["count_needed"],
                )
            )
            role_count += 1

    return len(SEED_HACKATHONS), role_count


def seed() -> None:
    with SessionLocal() as db:
        cleared_users = _clear_seed_users(db)

        for student in SEED_STUDENTS:
            user = User(
                name=student["name"],
                phone=student["phone"],
                pin_hash=_hash_pin(TEST_PIN),
                college=student["college"],
                is_seed=True,
                failed_attempts=0,
                locked_until=None,
            )
            db.add(user)
            db.flush()

            love_kw, good_at_kw = _derive_seed_keywords(student)
            db.add(
                Profile(
                    user_id=user.id,
                    skills=student["skills"],
                    tools=student["tools"],
                    role_wanted=student["role_wanted"],
                    working_style=student["working_style"],
                    availability=student["availability"],
                    past_hackathons=student["past_hackathons"],
                    github_url=student["github_url"],
                    bio=student["bio"],
                    love_keywords=love_kw,
                    good_at_keywords=good_at_kw,
                )
            )

        hackathons_seeded, roles_seeded = _upsert_seed_hackathons(db)
        db.commit()

    print(
        f"Cleared {cleared_users} prior seed users; seeded {len(SEED_STUDENTS)} students/profiles, "
        f"{hackathons_seeded} hackathons, and {roles_seeded} hackathon roles."
    )


if __name__ == "__main__":
    seed()
