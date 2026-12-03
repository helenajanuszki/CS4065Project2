CS4065 Project 2 - Simple Bulletin Board

Authors
-------
Darrell Dorn
Helena Januszki
Bill Diblasi


Overview
--------
This project implements a multi-user TCP bulletin board in Python 3. A server
provides one public board and four topic groups. Clients connect over TCP,
choose a unique username, join one or more groups, and exchange text posts.

The application uses only the Python standard library:
  - socket for TCP networking
  - threading for concurrent client connections
  - unittest and subprocess for integration tests


Project Structure
-----------------
Project2-Dorn-JanuszkiDiblasi/
  server.py       Starts the TCP server and handles board operations
  client.py       Interactive terminal client
  test_project.py Integration and edge-case tests
  README.txt      Setup and usage documentation


Requirements
------------
  - Python 3
  - TCP port 12345 available on the local machine

No third-party packages or build tools are required.

On Windows, the Python command is normally:
  python

On macOS or Linux, the Python command is normally:
  python3


Start the Server
----------------
Open a terminal in the Project2-Dorn-JanuszkiDiblasi folder and run:

  python server.py

The server listens on:
  Address: 127.0.0.1
  Port:    12345

Keep this terminal open while clients are connected.

The server stores users, memberships, and messages in memory. Restarting the
server clears all users and posts.


Start a Client
--------------
Open a second terminal and run:

  python client.py

Enter a connection address and port when prompted:

  %connect 127.0.0.1 12345

The client will then request a username. Usernames must be non-empty and
cannot contain spaces or commas. Usernames must be unique among connected
users.

The client can be started in additional terminals to simulate multiple users.


Client Commands
---------------

Public board (group 0):
  %join                     Join the public board
  %post SUBJECT | BODY      Post a message to the public board
  %users                    List users in the public board
  %message <id>             Read a public-board message
  %leave                    Leave the public board

All boards (group 0 through group 4):
  %groups                   List all available groups
  %groupjoin <group>        Join a group by numeric ID or name
  %grouppost <group> SUBJECT | BODY
                            Post a message to a group
  %groupusers <group>       List users in a group
  %groupmessage <group> <id>
                            Read a message from a group
  %groupleave <group>       Leave a group

General:
  %help                     Display the command list
  %exit                     Disconnect from the server

Available groups:
  0 - public
  1 - sports
  2 - music
  3 - gaming
  4 - school


Usage Examples
--------------
  %join
  %post Meeting | The project meeting is tomorrow at 3 PM.
  %users
  %message 1
  %leave

  %groupjoin sports
  %grouppost sports Schedule | Practice begins at 5 PM.
  %groupusers sports
  %groupmessage sports 1
  %groupleave sports

  %groups
  %help
  %exit


Message Behavior
----------------
  - The subject and body are separated by a vertical bar (|).
  - Message IDs are local to each group and begin at 1.
  - Joining a group displays its existing user list and its most recent
    two messages.
  - Posting sends a preview to every current member of the group.
  - Reading a message by ID retrieves only that message's body.
  - A user must join a group before posting, reading, or listing its users.
  - Joining or leaving a group sends an informational notification to other
    current members.
  - Server broadcasts, posts, joins, and leaves are all sent as newline-
    terminated text lines.


Protocol Notes
--------------
The server reads one command per line. Internal commands include NAME,
GROUPS, JOIN, USERS, LEAVE, POST, MSG, and EXIT. Error responses use the
ERR prefix, successful responses use OK or other response prefixes, and
server notifications use INFO.

The server processes each client in a separate thread and protects shared
name, membership, and message data with a lock.


Running the Tests
-----------------
The integration test module is inside the project folder:

  test_project.py

The tests launch a real server process for each test method and connect using
TCP. Do not start server.py manually before running the tests.

Make sure port 12345 is not in use, then open a terminal in the
Project2-Dorn-JanuszkiDiblasi folder and run:

  python -m unittest -v test_project.py

For unittest discovery:

  python -m unittest discover -v

On macOS or Linux, replace python with python3:

  python3 -m unittest -v test_project.py


Test Coverage
-------------
The suite covers:
  - Commands sent before username selection
  - Empty, spaced, comma-containing, duplicate, and repeated usernames
  - Numeric and named group joins
  - Joining and leaving groups
  - Invalid and unknown groups
  - Posting, preview delivery, and message retrieval
  - Invalid and out-of-range message IDs
  - Join and leave notifications
  - Disconnect cleanup and username reuse
  - Blank lines, unknown commands, and clean exit
