import json
import os
import time
import math
from multiprocessing import Pool, cpu_count, current_process
from concurrent.futures import ThreadPoolExecutor

os.makedirs("generated_resumes", exist_ok=True)

# load data
with open("resumes.json") as f:
    resumes = json.load(f)

with open("jobs.json") as f:
    jobs = json.load(f)


# ------------------------------
# MATCHING
# ------------------------------

def skill_match(resume, job):

    r = set(resume["skills"])
    j = set(job["required_skills"])

    match = r.intersection(j)

    score = len(match)/len(j)*100

    time.sleep(0.2)

    return score, list(match)


# ------------------------------
# RESUME GENERATION
# ------------------------------

def generate_resume_text(resume, job, focus):

    base = f"""
Name: {resume['name']}

Applying for: {job['title']}
"""

    if focus=="skill":

        base += "\nSKILLS\n"

        for s in resume["skills"]:
            base+=f"- {s}\n"

    elif focus=="project":

        base += "\nPROJECTS\n"

        for p in resume["projects"]:
            base+=f"- {p}\n"

    elif focus=="ats":

        base += "\nKEYWORDS\n"

        for s in job["required_skills"]:
            base+=f"- {s}\n"

    elif focus=="minimal":

        base += "\nSUMMARY\nStrong candidate"

    elif focus=="research":

        base += "\nRESEARCH INTEREST\nAI and systems"

    return base


def save_resume(resume, job, focus, text):

    name = resume["name"].replace(" ","_")

    file = f"generated_resumes/{name}_{job['title'].replace(' ','_')}_{focus}.txt"

    with open(file,"w") as f:
        f.write(text)

    return file


# ------------------------------
# PARALLEL RESUME GENERATION
# ------------------------------

def generate_all_versions(resume, job, matched):

    focuses = ["skill","project","ats","minimal","research"]

    def worker(f):

        text = generate_resume_text(resume,job,f)

        file = save_resume(resume,job,f,text)

        return f,file

    with ThreadPoolExecutor() as ex:

        results = list(ex.map(worker, focuses))

    return results


# ------------------------------
# PARALLEL SCORING MODELS
# ------------------------------

def scoring_models(resume, job, matched, focus):

    skill_score = len(matched)/len(job["required_skills"])*100

    keyword_score = skill_score + (5 if focus=="ats" else 0)

    project_score = skill_score + (5 if focus=="project" else 0)

    rarity_score = skill_score + math.log(len(matched)+1)*5

    return {
        "skill":skill_score,
        "keyword":keyword_score,
        "project":project_score,
        "rarity":rarity_score
    }


def evaluate_resume(resume, job, matched, focus):

    scores = scoring_models(resume,job,matched,focus)

    final = sum(scores.values())/len(scores)

    return final


# ------------------------------
# INTERVIEW PROBABILITY
# ------------------------------

def interview_probability(score):

    prob = min(score + 5,100)

    return prob


# ------------------------------
# SKILL GAP ANALYSIS
# ------------------------------

def skill_gap(resumes,jobs):

    all_job_skills=set()

    for j in jobs:

        for s in j["required_skills"]:

            all_job_skills.add(s)

    resume_skills=set()

    for r in resumes:

        for s in r["skills"]:

            resume_skills.add(s)

    missing = all_job_skills - resume_skills

    return list(missing)


# ------------------------------
# PROCESS SINGLE RESUME-JOB PAIR
# ------------------------------

def process_pair(pair):

    resume,job = pair

    pid=current_process().pid

    log=[]

    log.append(f"\nProcessor {pid}")
    log.append(f"{resume['name']} → {job['title']}")

    match_score,matched = skill_match(resume,job)

    log.append(f"match score {match_score:.1f}")

    if match_score<30:

        log.append("skipped")

        return "\n".join(log),None

    versions = generate_all_versions(resume,job,matched)

    best_score=0
    best_file=None

    for focus,file in versions:

        score = evaluate_resume(resume,job,matched,focus)

        prob = interview_probability(score)

        log.append(f"{focus} score {score:.1f} prob {prob:.1f}")

        if score>best_score:

            best_score=score
            best_file=file

    log.append(f"applied using {best_file}")

    return "\n".join(log),(resume["name"],job["title"],best_score)


# ------------------------------
# MAIN PARALLEL EXECUTION
# ------------------------------

def parallel_run():

    pairs=[]

    for r in resumes:

        for j in jobs:

            pairs.append((r,j))

    start=time.time()

    with Pool(min(cpu_count(),8)) as p:

        results=p.map(process_pair,pairs)

    end=time.time()

    logs=[]
    scores=[]

    for l,s in results:

        logs.append(l)

        if s:
            scores.append(s)

    return logs,scores,end-start


# ------------------------------
# JOB PRIORITIZATION
# ------------------------------

def rank_jobs(scores):

    return sorted(scores,key=lambda x:x[2],reverse=True)


# ------------------------------
# RUN SYSTEM
# ------------------------------

if __name__=="__main__":

    print("\nPARALLEL INTELLIGENT JOB APPLICATION SYSTEM\n")

    logs,scores,time_taken = parallel_run()

    print("\nEXECUTION LOGS")

    for l in logs:

        print("\n----------------")

        print(l)

    print("\nJOB PRIORITY LIST")

    ranked = rank_jobs(scores)

    for r in ranked:

        print(r)

    print("\nSKILL GAP ANALYSIS")

    print(skill_gap(resumes,jobs))

    print("\nExecution time:",round(time_taken,2),"seconds")