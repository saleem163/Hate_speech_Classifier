from django.db.models import Count
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
import datetime
import openpyxl
from functools import lru_cache

import re
# Create your views here.
from Remote_User.models import ClientRegister_Model,hate_classify_prediction,detection_ratio,detection_accuracy

def login(request):

    login_error = False
    if request.method == "POST" and 'submit1' in request.POST:

        username = request.POST.get('username')
        password = request.POST.get('password')
        enter = ClientRegister_Model.objects.filter(username=username, password=password).first()
        if enter:
            request.session["userid"] = enter.id

            return redirect('ViewYourProfile')
        login_error = True

    return render(request,'RUser/login.html', {"login_error": login_error})

def Add_DataSet_Details(request):

    return render(request, 'RUser/Add_DataSet_Details.html', {"excel_data": ''})


def Register1(request):

    if request.method == "POST":
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        phoneno = request.POST.get('phoneno')
        country = request.POST.get('country')
        state = request.POST.get('state')
        city = request.POST.get('city')
        ClientRegister_Model.objects.create(username=username, email=email, password=password, phoneno=phoneno,
                                            country=country, state=state, city=city)

        return render(request, 'RUser/Register1.html')
    else:
        return render(request,'RUser/Register1.html')

def ViewYourProfile(request):
    userid = request.session.get('userid')
    if not userid:
        return redirect('login')
    obj = get_object_or_404(ClientRegister_Model, id=userid)
    return render(request,'RUser/ViewYourProfile.html',{'object':obj})


@lru_cache(maxsize=1)
def get_prediction_pipeline():
    import pandas as pd
    from sklearn.feature_extraction.text import CountVectorizer
    from sklearn.ensemble import VotingClassifier

    dataset = pd.read_csv('Tweet_Datasets.csv')

    def process_tweet(tweet):
        return " ".join(re.sub("(@[A-Za-z0-9]+)|([^0-9A-Za-z \\t])", " ", tweet.lower()).split())

    dataset.rename(columns={'class': 'label', 'tweet': 'review'}, inplace=True)
    dataset['results'] = dataset['label'].map({0: 0, 1: 1, 2: 2})
    dataset['review'] = dataset['review'].apply(process_tweet)

    cv = CountVectorizer()
    features = cv.fit_transform(dataset['review'])

    from sklearn.model_selection import train_test_split
    from sklearn.naive_bayes import MultinomialNB
    from sklearn import svm
    from sklearn.linear_model import LogisticRegression

    X_train, _, y_train, _ = train_test_split(
        features,
        dataset['results'],
        test_size=0.20,
        random_state=42,
    )

    models = [
        ('naive_bayes', MultinomialNB()),
        ('svm', svm.LinearSVC()),
        ('logistic', LogisticRegression(random_state=42, solver='lbfgs')),
    ]

    classifier = VotingClassifier(models)
    classifier.fit(X_train, y_train)
    return cv, classifier


def Predict_TweetClassify_Type(request):
    if request.method == "POST":
        Tweet_Message = request.POST.get('Tweet_Message')
        if request.method == "POST":

            Tweet_Message = request.POST.get('Tweet_Message')

        cv, classifier = get_prediction_pipeline()


        tweet_data = [Tweet_Message]
        vector1 = cv.transform(tweet_data).toarray()
        predict_text = classifier.predict(vector1)

        pred = str(predict_text).replace("[", "")
        pred1 = pred.replace("]", "")

        prediction = int(pred1)

        if prediction == 0:
            val = 'Hate Speech'
        elif prediction == 1:
            val = 'Offensive Speech'
        elif prediction == 2:
            val = 'Non Offensive Speech'

        print(val)
        print(pred1)

        hate_classify_prediction.objects.create(Tweet_Message=Tweet_Message, Prediction=val)

        return render(request, 'RUser/Predict_TweetClassify_Type.html',{'objs': val})
    return render(request, 'RUser/Predict_TweetClassify_Type.html')



