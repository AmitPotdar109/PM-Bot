from __future__ import annotations
from pathlib import Path
import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data'/'pm_bot_90day_dataset.csv'
MODELS=ROOT/'models'
MODELS.mkdir(exist_ok=True)

df=pd.read_csv(DATA)
text_cols=['category','issue_type','short_description','root_cause','recommended_action','assignment_group','configuration_item','region','priority']
df['ml_text']=df[text_cols].fillna('').agg(' '.join, axis=1)

# Retrieval model is unsupervised TF-IDF over rich local text.
vectorizer=TfidfVectorizer(ngram_range=(1,2), stop_words='english', min_df=2)
X=vectorizer.fit_transform(df['ml_text'])
joblib.dump({'vectorizer':vectorizer,'matrix':X,'records':df.to_dict('records')}, MODELS/'pm_bot_retrieval.joblib')

# Risk classifier predicts PRB candidate locally.
y=df['prb_candidate'].astype(int)
clf=Pipeline([
    ('tfidf', TfidfVectorizer(ngram_range=(1,2), stop_words='english', min_df=2)),
    ('lr', LogisticRegression(max_iter=1000, class_weight='balanced'))
])
X_train,X_test,y_train,y_test=train_test_split(df['ml_text'], y, test_size=0.2, random_state=42, stratify=y)
clf.fit(X_train,y_train)
pred=clf.predict(X_test)
print(classification_report(y_test,pred))
joblib.dump(clf, MODELS/'pm_bot_risk_classifier.joblib')
print(f'Saved models in {MODELS}')
