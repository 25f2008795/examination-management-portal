**login page**

"Hi, I'm Rananjay Singh, roll number 25F2008795. This is my MAD 1 project, an Examination Management Portal. It lets an Admin, Examiners and Students handle exams, slot booking and results in one place, instead of using spreadsheets and emails."



**vs code**

"I used Flask, Jinja2, Bootstrap and SQLite. The code is split by role, with separate files for Admin, Examiner and Student, and all the tables are in models.py. The database and the Admin account are created by the code on the first run.

&#x20;   The main idea is simple: an exam is open for slot creation or booking only when the Admin's status switch allows it, and today's date is inside the dates set for it."



**Log in as admin**

This is the Admin dashboard, showing counts for courses, exams, examiners, students, slots and bookings.

&#x20;   First I add a course. Course codes are unique, so adding the same code again gives an error.



Now i'll go to examiners

This examiner registered by themselves, but they can't use the portal until I approve them here. I can also deactivate an examiner later.

&#x20;   Now I'll create an exam for the course. It only needs a name, type, duration and maximum marks.

On the Timeline page I set the dates for slot creation and booking. The status here is the Admin's open and close switch. I'm setting it to Slot Creation, so examiners can now make slots.



**Click Examiners, tick the examiner, save**

I assign the examiner to this exam, and then add the marking criteria, which is the rubric. The total can't go above the exam's maximum marks, so this extra one gets rejected.



**log in as the examiner**

This is the examiner's side. They only see the exams assigned to them, and they can create slots only while slot creation is open. I'll make two slots, one that fits a single student and one that fits two.



now on the admin window, i'll open Timeline for the exam, set the status to Booking Open, and save. Then switch to the examiner's My Slots.

Now I open booking. Look at the examiner's slots: the Edit and Delete buttons have disappeared, because slots can only be changed before booking starts."



**first student. Open the exam**

Students can search and filter exams. I'll book the slot that has one seat. As soon as it's booked, the slot shows as Full automatically."

&#x20;   If I try to book the same exam again, it's blocked. A student can't hold two bookings for one exam.



**Open My Bookings**

A student can cancel while booking is still open. The seat goes back and the slot becomes Available again."



**second student**

A second student can't take a full slot, so overbooking isn't possible."



**As Admin**

The Admin sees all slots and bookings in one place. If needed, I can reschedule a booking to another slot, and the seat counts update in both. I can also change the examiner of a slot. And there's a search by name or ID for students, examiners, exams and bookings."



**As the examiner**

After the exam, the examiner gives marks for each rubric criterion and writes remarks. An examiner can only evaluate students booked in their own slots."



**As Admin**

The student can't see anything until the Admin publishes the results. After I publish, the student sees the marks for each criterion and the remarks."



**While logged in as a student, type /admin/dashboard in the address bar and show the 403 page.**

"If a student tries to open an admin page, they get a 403 error. Each role can only open its own pages."



That's my Examination Management Portal. I focused on role-based access, the date and status rules for slots and booking, no overbooking, no duplicate bookings, and rubric-based evaluation. Thanks for watching.

