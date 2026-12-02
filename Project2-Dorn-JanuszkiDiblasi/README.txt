Darrell Dorn, Helena Januszki, Bill Diblasi

CS4065 Project 2 - Simple Bulletin Board
Language: Python 3 (both client and server)
Uses only the built-in socket and threading modules.

HOW TO RUN
1. Install Python 3 (python.org). No other installs are needed.
2. No Makefile is needed because Python has no compile step.
3. Open a terminal in this folder and start the server:
       python server.py
   The server listens on 127.0.0.1, port 12345.
4. Open another terminal for each user and start a client:
       python client.py
5. In the client, type:
       %connect 127.0.0.1 12345
   Then enter a username when asked.

Note: on Mac/Linux use python3 instead of python.

COMMANDS
Part 1 (public board, which is group 0):
  %join                     join the public board
  %post subject | body      post a message (the | splits subject and body)
  %users                    list users on the public board
  %message <id>             read the full message with that id
  %leave                    leave the public board
Part 2 (5 groups: 0 public, 1 sports, 2 music, 3 gaming, 4 school):
  %groups                   list all groups
  %groupjoin <group>        join a group (by id or name)
  %grouppost <group> subject | body
  %groupusers <group>
  %groupmessage <group> <id>
  %groupleave <group>
Other:
  %help                     show the command list
  %exit                     disconnect and quit

Usability notes that differ from the suggested commands:
  - Subject and body are separated with the | character.
  - Message ids count up separately in each group (1, 2, 3...).

HOW IT WORKS
- Plain text protocol, one line per message, over TCP sockets.
- The server uses one thread per client and one lock for shared data.
- The public board is just group 0, so Part 1 and Part 2 are one codebase
  and users can use both without disconnecting.
- A user must join a group before posting, reading, or listing users in it.
- A new user sees the last 2 messages and the user list when joining.
- The server tells other group members when someone joins or leaves.

MAJOR ISSUES AND HOW WE HANDLED THEM
- TCP can glue messages together, so we read one line at a time with
  makefile() and readline().
- The client needs to print server notifications at any time, so it
  uses a separate thread for listening.
- Many threads share the groups and users data, so we use a lock.
- Usernames are unique across the whole server (duplicates are rejected).