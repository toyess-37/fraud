import datetime as dt

import numpy as np

# Given names and surnames by broad region, so that a name says something about a town.
GIVEN_M = ("Aarav Abhishek Ajay Akash Amit Anil Arjun Arun Ashok Bikash Chandan Deepak Dinesh Ganesh Gopal Harish "
           "Imran Irfan Jitendra Karthik Kiran Lokesh Mahesh Manoj Mohammed Mukesh Naveen Nikhil Pankaj Prakash "
           "Pranab Rahul Rajesh Rakesh Ramesh Ravi Rohit Sachin Salman Sandeep Sanjay Santosh Shankar Siddharth "
           "Sunil Suresh Tapan Uday Vijay Vikram Vinod Yogesh").split()
GIVEN_F = ("Aisha Anita Anjali Archana Asha Bharati Deepa Divya Farida Fatima Geeta Jyoti Kavita Kavya Komal Lakshmi "
           "Lalita Madhuri Mamata Manju Meena Mina Nasreen Neha Nisha Pallavi Pooja Priya Radha Rani Rekha Renu "
           "Ritu Rupali Sabina Sangeeta Sarita Savita Seema Shabnam Shalini Shanti Sita Sneha Sunita Swati Uma "
           "Usha Vandana Zarina").split()
SURNAMES = {
    "north": "Sharma Verma Yadav Singh Gupta Mishra Tiwari Pandey Chauhan Maurya Khan Ansari Kumar Saxena Jatav Rawat Rajput Dubey".split(),
    "east": "Das Ghosh Roy Mondal Saha Baruah Kalita Saikia Bora Nath Sahu Behera Pradhan Mahato Murmu Begum Ali Hazarika Dey".split(),
    "south": "Reddy Rao Naidu Nair Menon Pillai Iyer Gowda Shetty Murugan Selvam Raju Krishnan Kumar Shaikh Basha Varma Hegde".split(),
    "west": "Patil Jadhav Shinde Pawar More Patel Shah Desai Solanki Parmar Rathod Chavan Gaikwad Shaikh Joshi Kulkarni Thakor Meena".split(),
}

# First pin of a Tier 2-4 town's sorting district (India Post), with region.
TOWNS = {
    "north": [221001, 273001, 211001, 208001, 282001, 250001, 243001, 244001, 202001, 284001, 800001, 823001, 842001,
              812001, 851101, 846001, 141001, 144001, 143001, 147001, 151001, 125001, 124001, 132001, 248001, 249401,
              263139, 180001, 452001, 462001, 474001, 482001, 456001, 470001, 486001, 492001, 495001, 491001],
    "east": [781001, 785001, 788001, 784001, 786001, 834001, 826001, 831001, 827001, 753001, 760001, 768001, 769001,
             756001, 734001, 713301, 713201, 732101, 713101, 795001, 799001, 793001],
    "south": [520001, 522001, 524001, 518001, 517501, 506001, 505001, 503001, 507001, 580020, 590001, 570001, 577001,
              583101, 585101, 625001, 636001, 620001, 627001, 638001, 632001, 673001, 680001, 691001, 678001],
    "west": [302001, 342001, 324001, 313001, 334001, 305001, 301001, 321001, 440001, 422001, 431001, 413001, 416001,
             444601, 431601, 395001, 360001, 364001, 361001],
}
BANKS = "SBIN PUNB BARB CNRB UBIN IDIB BKID CBIN UCBA IOBA HDFC ICIC UTIB KKBK INDB FDRL BDBL AIRP IPOS JAKA".split()

EPOCH = dt.date(1950, 1, 1)


def pick(rng, seq, p=None):
    return seq[int(rng.choice(len(seq), p=p))]


def zipf_weights(k, s):
    w = 1.0 / (2 + np.arange(k)) ** s
    return w / w.sum()


def random_dob(rng, style):
    if style["age"] == "young":
        age = float(min(62, 19 + rng.gamma(2.2, 5.5)))
    else:
        age = float(rng.uniform(21, 60))
    days = int(age * 365.25) + int(rng.integers(0, 30))
    d = dt.date(2026, 9, 1) - dt.timedelta(days=days)
    if rng.random() < style["jan1"]:
        d = d.replace(month=1, day=1)
    return d


def misspell(rng, name):
    # The small edits a person makes when retyping the same name to look new.
    swaps = [("aa", "a"), ("a", "aa"), ("i", "ee"), ("ee", "i"), ("sh", "s"), ("v", "w"), ("th", "t"), ("u", "oo"),
             ("y", "i"), ("kh", "k"), ("ks", "x")]
    parts = name.split()
    k = int(rng.integers(0, 6))
    if k == 0 and len(parts) > 1:
        return parts[0][0] + ". " + parts[-1]
    if k == 1 and len(parts) > 1:
        return parts[0] + " " + pick(rng, ["Kumar", "Kr", "Lal", "Devi", "Bhai", "Prasad"]) + " " + parts[-1]
    if k == 2 and len(parts) > 1:
        return parts[-1] + " " + " ".join(parts[:-1])
    if k == 3:
        i = int(rng.integers(1, max(2, len(name) - 1)))
        return name[:i] + name[i + 1:] if name[i] != " " else name + name[-1]
    if k == 4:
        i = int(rng.integers(1, max(2, len(name) - 1)))
        return name[:i] + name[i] + name[i:] if name[i] != " " else name
    low = name.lower()
    hits = [s for s in swaps if s[0] in low[1:]]
    if not hits:
        return name
    a, b = pick(rng, hits)
    i = low.index(a, 1)
    return name[:i] + b + name[i + len(a):]


def nudge_dob(rng, d):
    k = int(rng.integers(0, 4))
    if k == 0:
        return d + dt.timedelta(days=int(rng.integers(-3, 4)))
    if k == 1 and d.day <= 12:
        return d.replace(month=d.day, day=d.month)
    if k == 2:
        return d.replace(year=d.year + int(rng.choice([-1, 1])), day=min(d.day, 28))
    return d.replace(day=int(rng.integers(1, 29)))
