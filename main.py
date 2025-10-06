from flask import Flask, request, render_template, session, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import Integer, String, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from flask_uploads import UploadSet , IMAGES , configure_uploads
import random
import string
import hashlib 
import os
import hmac
import json
import datetime
from ast import literal_eval

app = Flask('__name__', template_folder="template")

UPLOAD_FOLDER = os.getenv('UPLOAD_PATH')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'pdf'}

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///chatapp'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = os.getenv('APP_SECRET')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['UPLOADED_PHOTOS_DEST'] = UPLOAD_FOLDER


database = SQLAlchemy()
database.init_app(app)

def igen(length: int) -> str:
    """
    Generates random codes of specified length.

    Args:
        length (int): Length of the generated code.

    Returns:
        str: Generated code.
    """
    letters_and_digits = string.ascii_letters + string.digits
    genid = ''.join((random.choice(letters_and_digits) for i in range(length)))
    return genid

# User database table 
class users(database.Model):
    """
    Represents the users table in the database.
    """
    num: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String)
    name: Mapped[str] = mapped_column(String)
    email: Mapped[str] = mapped_column(String)
    password: Mapped[str] = mapped_column(String)
    userid: Mapped[str] = mapped_column(String)
    dp: Mapped[str] = mapped_column(String, default="original.jpg")


# Admin database table
class admin(database.Model):
    """
    Represents the admin table in the database.
    """
    num: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String)
    name: Mapped[str] = mapped_column(String)
    email: Mapped[str] = mapped_column(String)
    password: Mapped[str] = mapped_column(String)
    userid: Mapped[str] = mapped_column(String)

# chatBox datatable
class chatBox(database.Model):
    """
    Represents the chatBox table in the database.
    """
    num: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    chatUserOne: Mapped[str] = mapped_column(String)
    chatUserTwo: Mapped[str] = mapped_column(String)
    chatId: Mapped[str] = mapped_column(String)
    dateTime: Mapped[str] = mapped_column(String)

# message datatable
class message(database.Model):
    """
    Represents the message table in the database.
    """
    num: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    chatId: Mapped[str] = mapped_column(String)
    message: Mapped[str] = mapped_column(String)
    dateTime: Mapped[str] = mapped_column(String)
    user: Mapped[str] = mapped_column(String)
    dp: Mapped[str] = mapped_column(String)

# friends datatable
class friends(database.Model):
    """
    Represents the friends table in the database.
    """
    num: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    userOne: Mapped[str] = mapped_column(String)
    userTwo: Mapped[str] = mapped_column(String)
    dateTime: Mapped[str] = mapped_column(String)
    friends: Mapped[bool] = mapped_column(Boolean, default=False)
    request: Mapped[str] = mapped_column(String)


class audit(database.Model):
    """
    Represents the audit table in the database.
    """
    num: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    action: Mapped[str] = mapped_column(String)
    time: Mapped[str] = mapped_column(String)
    doneBy: Mapped[str] = mapped_column(String)
    


class user_configs:
    """
    Manages user configurations.
    """
    user_objs = {}

    def __init__(self, sess, theme="dark"):
        """
        Initializes user configurations.
        """
        self.user = session[sess]
        self.theme = theme
        self.user_objs[session[sess]] = self

def hash_password(password):
    """
    Hashes a password using HMAC and SHA-512.
    """
    return hmac.new(str(os.getenv('SECRET_KEY')).encode(), str(password).encode(), digestmod=hashlib.sha512).hexdigest()

def file_save(file,path):
    file_ext = file.filename.split('.')[-1]
    while True:
        file_name = igen(16)
        if not os.path.exists(f'./static/user_uploads/avatar/{file_name}.{file_ext}'):
            break
    file.save(dst=f"{os.path.abspath(f'static/user_upload/{path}/{file_name}.{file_ext}')}")
    return f"{file_name}.{file_ext}"

@app.route('/')
def homePage():
    """
    Renders the home page.
    """
    return render_template('home.html')

@app.route('/register/', methods=["POST", "GET"])
def registerUser():
    """
    Handles user registration.
    """
    if 'user' not in session:
        return render_template('register.html')
    else:
        return redirect(url_for('account'))

@app.route('/login/')
def loginUser():
    """
    Handles user login.
    """
    if 'user' not in session:
        return render_template('login.html')
    else:
        return redirect(url_for('account'))
        
@app.route('/api/v1/<route>/', methods=["POST"])
def apiv1(route):
    """
    Handles API v1 routes for user signup, admin login, user login, and theme change.
    """
    
    if request.form.get('route','None') == "pictures":
            pfp = request.files.get('profile_picture',None)
            
            user_info = users.query.filter_by(username=session['user']).first()
            if pfp != None:
                old_name = user_info.dp
                profile_file_name = file_save(pfp,"avatar")
                user_info.dp = profile_file_name
                # if old_name != "original.jpg":
                #     try:
                #         os.remove(path=f"{os.path.abspath(f'static/user_upload/avatar/{old_name}')}")
                #     except:
                #         pass
            else:
                profile_file_name = user_info.dp
            database.session.commit()
            return {
                'response':200, 'message':'Updates Successful','profile_picture':profile_file_name
                }
    elif request.form.get('route','None') == "passwordUpdate":
            user_data = users.query.filter_by(username=session['user']).first()
            oldPass = request.form.get('oldPass')
            newPass = request.form.get('newPass')
            cnfPass = request.form.get('cnfPass')
            oldHash = hash_password(oldPass)
            if user_data.password == oldHash:
                if newPass == cnfPass:
                    newHash = hash_password(newPass)
                    user_data.password = newHash
                    database.session.commit()
                    return{
                        'response':'200',
                        'message':'Password successfully changed.'
                    }
                else:
                    return{
                        'response':'400',
                        'message':'Confirming Password does not match the new password.'
                    }
            else:
                return{
                        'response':'400',
                        'message':'Incorrect old password.'
                    }
    if route == "userupdate":
        name = request.json.get('name',None)
        email = request.json.get('email',None)
        username = request.json.get('username',None)
        user_data = users.query.filter_by(username=session['user']).first()

        if 'user' in session:
            user_data.name = name
            check_email = users.query.filter_by(email=email).first()
            if not check_email or email == user_data.email:
                user_data.email = email
            else:
                return {'response':401, 'message':'Email already in use!'}
            check_username = users.query.filter_by(username=username).first()
            if not check_username or username == user_data.username:
                messageUserUpdate = message.query.filter_by(user=session['user']).all()
                for messages in messageUserUpdate:
                    messages.username = username
                
                
                listA = friends.query.filter_by(userOne=session['user']).all()
                listB = friends.query.filter_by(userTwo=session['user']).all()

                for friend in listA:
                    friend.userOne = username
                
                for friend in listB:
                    friend.userTwo = username

                listC = chatBox.query.filter_by(chatUserOne=session['user']).all()
                listD = chatBox.query.filter_by(chatUserTwo=str([session['user']])).all()

                for friend in listC:
                    friend.chatUserOne = username

                for friend in listD:
                    friend.chatUserTwo = str([username,])

                user_data.username = username
                session['user'] = username
            else:
                return {'response':401, 'message':'Username already in use!'}
            database.session.commit()
            return {'response':200,'message':"User Profile update successful!"}


    if route == "signup":
        name = request.json.get('name')
        username = request.json.get('username')
        email = request.json.get('email')
        password = request.json.get('password')
        cnf_password = request.json.get('cnfpassword')

        check_username = users.query.filter_by(username=username).first()
        check_email = users.query.filter_by(email=email).first()
        
        if check_email:
            return {
                'response': 409, 'message': 'Email already in use.'
            }
        if email.find("@") == -1:
            return {
                'response': 409, 'message': 'Invalid Email.'
            }
        if check_username:
            return {
                'response': 409, 'message': 'Username already in use.'
            }

        if str(username).rstrip(' ').find(' ') != -1 or str(username).rstrip(' ').find('@') != -1:
            return {
                'response': 400, 'message': 'Username cannot contain @ or spaces in it.'
            }

        if password != cnf_password:
            return {
                'response': 304, 'message': "Password doesn't match the confirming password."
            }
        
        if '' not in [password, cnf_password, name, username, email]:
            user_id = igen(32)
            registration = users(name=name, username=username, email=email, password=hash_password(password), userid=user_id)
            database.session.commit()
            database.session.add(registration)
            database.session.commit()
            return {
                'response': 200, 'message': "Account Created"
            }
        else:
            return {
                'response': 400, 'message': "Fill all the fields required"
            }
    elif route == "admin":
        username = str(request.json.get('username')).rstrip(' ')
        password = request.json.get('password')
        password_hash = hash_password(password)
       
        if username.find('@') == -1:
            check_username = admin.query.filter_by(username=username).first()
        else:
            check_username = admin.query.filter_by(email=username).first()

        

        if check_username:
            user_password = check_username.password
            if user_password == password_hash:
                session['admin'] = check_username.username
                return {
                    'response': 200, 'message': 'Logged In!'
                }
            else:
                return {
                    'response': 403, 'message': 'Username or Password incorrect.'
                }
        else:
            return {
                'response': 403, 'message': 'Username or Password incorrect.'
            }
    elif route == "login":
        username = str(request.json.get('username')).rstrip(' ')
        password = request.json.get('password')
        password_hash = hash_password(password)
        
        if username.find('@') == -1:
            check_username = users.query.filter_by(username=username).first()
        else:
            check_username = users.query.filter_by(email=username).first()

        if check_username:
            user_password = check_username.password
            if user_password == password_hash:
                session['user'] = check_username.username
                auditLog = audit(action=f"login",time=str(datetime.datetime.now()), doneBy=session['user'])
                database.session.add(auditLog)
                database.session.commit()
                return {
                    'response': 200, 'message': 'Logged In!'
                }
            else:
                return {
                    'response': 403, 'message': 'Username or Password incorrect.'
                }
        else:
            return {
                'response': 403, 'message': 'Username or Password incorrect.'
            }
    elif route == "theme":
        current = request.json.get('current', 'light')
        theme = current
        if current not in ['dark', 'light']:
            current = 'light' 
        
        if 'theme' in session:
            session.pop('theme')
           
        session['theme'] = theme 
        return {
            'response': 200
        }

@app.route('/manage/')
def userList():
    """
    Renders the user list page for admin users.
    """
    if 'admin' in session:
        userlist = users.query.all()
        return render_template('userlist.html', userlist=userlist)
    
@app.route('/api/v2/<route>/', methods=["POST"])
def apiv2(route):
    """
    Handles API v2 routes for messaging, friend requests, and friend responses.
    """

    if 'user' not in session:
        return redirect(url_for('loginUser'))

    if route == 'attachment':
        
        img_file = request.files.get('attachmentPicture',None)
        
        chatId = request.form.get('chatId',None)
        file_name = file_save(img_file,"message")
        
        if chatId:
            chat = chatBox.query.filter_by(chatId=chatId).first()
            if file_name.split('.')[-1].lower() == 'pdf':
                prefix = "pdf"
            else:
                prefix = "image"
            if chat:
                addMessage = message(
                    chatId=chatId,
                    message=f"{prefix}::/static/user_upload/message/{file_name}",
                    dateTime=str(datetime.datetime.now()),
                    user = session['user'],
                    dp = users.query.filter_by(username=session['user']).first().dp
                )
                database.session.add(addMessage)
                database.session.commit()
                return {'response': 200, 'message': 'sent'}
        else:
            return '', 403


    if route == "message":
        """
        Handles sending messages in a chat.
        """
        chatId = request.json.get('chatId')
        if chatId:
            chat = chatBox.query.filter_by(chatId=chatId).first()
            if chat:
                addMessage = message(
                    chatId=chatId,
                    message=request.json.get('textMessage', None),
                    dateTime=str(datetime.datetime.now()),
                    user=request.json.get('username', 'poof'),
                    dp = users.query.filter_by(username=request.json.get('username', 'kingslayer')).first().dp
                )
                database.session.add(addMessage)
                database.session.commit()
                return {'response': 200, 'message': 'sent'}
        else:
            return '', 403

    elif route == "request":
        """
        Handles sending friend requests.

        """
        userId = request.json.get('user')
        activeUser = session['user']

        userOne = users.query.filter_by(username=activeUser).first()
        userTwo = users.query.filter_by(username=userId).first()

        if userTwo:
            addFriend = database.session.execute(database.select(friends).filter_by(userOne=activeUser)).scalar()
            
            if addFriend is None:
                addSelf = friends(
                    userOne=userOne.username,
                    userTwo=userOne.username,
                    dateTime=str(datetime.datetime.now()),
                    friends=True,
                    request=igen(64)
                )
                database.session.add(addSelf)
                database.session.commit()

            addFriend = friends.query.filter_by(userOne=activeUser).all()
            for req in addFriend:
                if req.userTwo == userTwo.username:
                    return {'response': 403, 'message': 'Request already sent!'}

            if userOne.username != userTwo.username:
                addFriend = friends(
                    userOne=userOne.username,
                    userTwo=userTwo.username,
                    dateTime=str(datetime.datetime.now()),
                    request=igen(64)
                )
                database.session.add(addFriend)
                database.session.commit()
            else:
                return {'response': 403, 'message': 'You are already your friend'}

            return {'response': 200, 'message': 'Request sent!'}
        else:
            return {'response': 404, 'message': 'user does not exist'}

    elif route == "friend":
        """
        Handles responding to friend requests.

        """
        response = request.json.get('response', None)

        if response in ['yes', 'no']:
            activeUser = users.query.filter_by(username=session['user']).first()
            requestFor = request.json.get('reqId', None)

            if requestFor:
                req = friends.query.filter_by(request=requestFor).first()
                if response == 'yes' and not req.friends:
                    req.friends = True
                    addMessage = chatBox(
                        chatUserOne=req.userOne,
                        chatUserTwo=str([req.userTwo]),
                        dateTime=str(datetime.datetime.now()),
                        chatId=igen(64)
                    )
                    database.session.add(addMessage)
                    database.session.commit()
                    return {'response': 200, 'message': 'Request accepted'}
                elif req.friends:
                    return {'response': 200, 'message': 'You are friends'}
                else:
                    database.session.delete(req)
                    database.session.commit()
                    return {'response': 200, 'message': 'Request rejected'}
        
    elif route == "fetch":
        cat = request.json.get('cat',None)
        if cat == "requests":
            penReq = friends.query.filter_by(userTwo=session['user']).all()
            return penReq
        elif cat == "messageUpdate":
            retMess = ""
            last_num = request.json.get("lastNum",0)
            chatId = request.json.get('chatId',None)
            
            chats = message.query.filter_by(chatId=chatId).all()
            
            if int(last_num) == len(chats):
                return {'response':200,'message':retMess,'num':len(chats)}
            
            for chatN in chats[-(len(chats)-last_num):]:
                if chatN.message.startswith('image::'):
                    addMessage = f'<img style="width:200px !important;" id="chat-{ chatN.num }" src="{ chatN.message[7:] }">'
                elif chatN.message.startswith('pdf::'):
                    addMessage = f"""
                    <div class='d-flex justify-content-start flex-row btn' onclick='openAttachment("{(chatN.message).split("/")[-1]}")'>
                        <img class="p-2 mb-2" src="/static/images/icons/pdf.png" style="width: 50px; height: 50px; justify-self: center; align-items: center; display: flex;">
                        <div class="d-flex justify-content-center align-items-center">PDF File</div>
                    </div>
"""
                else:
                    addMessage = f'<p class="mx-2">{chatN.message}</p>'
                retMess += f"""<div class="w-100 d-flex flex-row my-3">
                        <img class="rounded-circle border border-success p-2 mb-2" style="height: 64px; width: 64px;" src="/static/user_upload/avatar/{chatN.dp}">
                        <div class="d-flex flex-column">
                            <h5 class="h5 mx-2">{chatN.user}</h5>
                            {addMessage}            
                            
                        </div>
                    </div>\n"""
                
            return {'response':200,'message':retMess,'num':len(chats)}
    elif route == 'delete':
        if 'admin' in session:
            user = users.query.filter_by(username=request.json.get('username','kingslayer')).first()
            database.session.delete(user)
            database.session.commit()
            return {'response':200,'message':'Account deleted!'}
             
@app.route('/search/')
def search_user():
    """
    Handles user search functionality.

    Retrieves the search term from the query parameters and searches for users
    whose username or name contains the search term (case-insensitive).
    """
    search_term = request.args.get('query')
    all_users = users.query.all()
    relative_search = []
    for user in all_users:
        if user.username.lower().find(search_term.lower()) != -1:
            relative_search.append(user)
            continue
        if user.name.lower().find(search_term.lower()) != -1:
            relative_search.append(user)
    if len(relative_search) < 1:
        relative_search = None
    return render_template('search.html', results=relative_search, query=search_term)


@app.route('/account/')
def account():
    """
    Renders the account page for the logged-in user.
    """
    if 'user' in session:
        user_data = users.query.filter_by(username=session['user']).first()
        requests = friends.query.filter_by(userTwo=session['user']).all()
        reqLen = 0
        for items in requests:
            if items.friends == False:
                reqLen += 1
                break
        return render_template('account.html', account_info=user_data, requests=requests, reqLen=reqLen)
    else:
        return redirect(url_for('loginUser'))  


@app.route('/message/')
@app.route('/message/<chatId>/')
def messages(chatId=None):
    """
    Renders the messages page for the logged-in user.
    """
    if 'user' in session:
        user_data = users.query.filter_by(username=session['user']).first()
        chatOne = chatBox.query.all()
        friend = friends.query.all()
        relativeChat = []
        chatName = {}
        chatDp = {}
        for chat in chatOne:
            if chat.chatUserOne == session['user']:
                relativeChat.append(chat)
                chatName[chat.num] = literal_eval(chat.chatUserTwo)[0]
                
                chatDp[chat.num] = users.query.filter_by(username=literal_eval(chat.chatUserTwo)[0]).first().dp
            elif session['user'] in literal_eval(chat.chatUserTwo):
                relativeChat.append(chat)
                chatName[chat.num] = chat.chatUserOne
                chatDp[chat.num] = users.query.filter_by(username=chat.chatUserOne).first().dp

        relativeFriends = []
        for request in friend:
            if (request.userOne == session['user'] or request.userTwo == session['user']) and request.friends:
                relativeFriends.append(request)
        
        chats = []
        chatThere = False
        contentLen = 0
        if chatId:
            chats = message.query.filter_by(chatId=chatId).all()
            contentLen = len(chats)
            if len(chats) > 0:
                chatThere = True

        return render_template('message.html', account_info=user_data, relativeChat=relativeChat, relativeFriends=relativeFriends, chatName=chatName, chat=chats, chatThere=chatThere, contentLen=contentLen, chatId=chatId,chatDp=chatDp)
    else:
        return redirect(url_for('loginUser'))  


@app.route('/admin/')
def adminLogin():
    """
    Renders the admin login page.
    """
    return render_template('adminLogin.html')


@app.route('/audit/')
def auditLog():
    if 'admin' in session:
        audits = audit.query.all()
        return render_template('audit.html',auditlog=audits)
    else:
        return render_template('adminLogin.html')


@app.route('/logout/')
def logout():
    """
    Handles user logout.
    """
    
    if 'user' in session:
        auditLog = audit(action=f"logout",time=str(datetime.datetime.now()), doneBy=session['user'])
        session.pop('user')
    if 'admin' in session:
        auditLog = audit(action=f"logout",time=str(datetime.datetime.now()), doneBy=session['admin'])
        session.pop('admin')
    
    database.session.add(auditLog)
    database.session.commit()

    return redirect(url_for('homePage'))


if __name__ == '__main__':
    with app.app_context():
        database.create_all()
    app.run(debug=True, host='0.0.0.0', port=4000)