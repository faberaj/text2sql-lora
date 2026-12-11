# Hand-read sample: 40 failures of r32_lr2e-4_e1_test.jsonl (seed 0)

Rule and hand label agree on 25 of 40. DEFENSIBLE marks a prediction that a person could accept; RIGHT marks one that is correct.

## #107 · e_commerce · rule: wrong join path

- Question: What are the email addresses, cities, and counties listed for all cusomters who are from the gender that orders less often?
- Gold: `SELECT email_address ,  town_city ,  county FROM Customers WHERE gender_code  =  ( SELECT gender_code FROM Customers GROUP BY gender_code ORDER BY count(*) ASC LIMIT 1 )`
- Pred: `SELECT T1.email_address , T1.town_city , T1.county FROM customers AS T1 JOIN orders AS T2 ON T1.customer_id = T2.customer_id GROUP BY T1.gender_code ORDER BY count(*) ASC`
- Rule detail: gold ['customers'] pred ['customers', 'orders']
- Hand label: **wrong aggregation or grouping**. groups by gender and returns rows per group instead of filtering customers by the rarer gender

## #279 · customers_and_orders · rule: wrong table or column

- Question: Show all customer names with the  payment method code used by least number of customers.
- Gold: `SELECT customer_name FROM Customers WHERE payment_method_code  =  ( SELECT payment_method_code FROM Customers GROUP BY payment_method_code ORDER BY count(*) ASC LIMIT 1)`
- Pred: `SELECT T1.customer_name , T2.payment_method_code FROM Customers AS T1 JOIN Customers AS T2 ON T1.customer_id = T2.customer_id GROUP BY T2.payment_method_code ORDER BY count(*) LIMIT 1`
- Rule detail: only gold [] only pred ['customer_id']
- Hand label: **wrong aggregation or grouping**. a self-join and one grouped row instead of a filter on the rarest payment method

## #394 · government_shift · rule: wrong condition value

- Question: Which services have been rated as "unsatisfied" in customers and services details? Give me the service_details.
- Gold: `SELECT DISTINCT t1.service_details FROM services AS t1 JOIN customers_and_services AS t2 ON t1.service_id  =  t2.service_id WHERE t2.customers_and_services_details  =  "Unsatisfied"`
- Pred: `SELECT T1.service_details FROM Services AS T1 JOIN Customers_and_services AS T2 ON T1.Service_id = T2.Service_id WHERE T2.customers_and_services_details = 'unsatisfied'`
- Rule detail: gold {'Unsatisfied': 1} pred {'unsatisfied': 1}
- Hand label: **wrong condition value**. 'unsatisfied' vs 'Unsatisfied' (case)

## #424 · vehicle_rent · rule: invalid SQL

- Question: What are the names and total rental hours for each vehicle?
- Gold: `SELECT T2.name ,  sum(T1.total_hours) FROM renting_history AS T1 JOIN vehicles AS T2 ON T1.vehicles_id  =  T2.id GROUP BY T2.id`
- Pred: `SELECT T1.name , sum(T3.total_hours) FROM Vehicles AS T1 JOIN Renting_history AS T2 ON T1.id = T2.vehicles_id JOIN Customers AS T3 ON T2.customer_id = T3.id GROUP BY T1.id`
- Error: OperationalError: no such column: T3.total_hours
- Rule detail: unknown or ambiguous column
- Hand label: **invalid SQL**. an extra join to Customers and total_hours taken from the wrong alias

## #435 · vehicle_rent · rule: wrong table or column

- Question: Find the name and powertrain type of the cars that rented for more than 30 total hours.
- Gold: `SELECT T2.name ,  T2.Type_of_powertrain FROM renting_history AS T1 JOIN vehicles AS T2 ON T1.vehicles_id  =  T2.id GROUP BY T1.vehicles_id HAVING sum(T1.total_hours)  >  30`
- Pred: `SELECT T1.name , T1.type_of_powertrain FROM Vehicles AS T1 JOIN Renting_history AS T2 ON T1.id = T2.vehicles_id GROUP BY T2.customer_id HAVING sum(T2.total_hours) > 30`
- Rule detail: only gold [] only pred ['customer_id']
- Hand label: **wrong aggregation or grouping**. groups by customer instead of vehicle

## #505 · cre_Students_Information_Systems · rule: invalid SQL

- Question: How many students have gone through a detention?
- Gold: `SELECT count(DISTINCT student_id) FROM Detention`
- Pred: `SELECT count(DISTINCT student_id) FROM detentions`
- Error: OperationalError: no such table: detentions
- Rule detail: unknown table
- Hand label: **invalid SQL**. writes detentions for the table Detention (plural drift)

## #506 · cre_Students_Information_Systems · rule: invalid SQL

- Question: Count the number of students who have a detention record.
- Gold: `SELECT count(DISTINCT student_id) FROM Detention`
- Pred: `SELECT count(*) FROM detentions`
- Error: OperationalError: no such table: detentions
- Rule detail: unknown table
- Hand label: **invalid SQL**. writes detentions for the table Detention (plural drift)

## #543 · book_1 · rule: duplicate rows

- Question: Show the titles of books that have been ordered.
- Gold: `SELECT DISTINCT T1.title FROM book AS T1 JOIN books_order AS T2 ON T1.isbn  =  T2.isbn`
- Pred: `SELECT T2.title FROM Books_order AS T1 JOIN book AS T2 ON T1.isbn = T2.ISBN`
- Rule detail: gold 5 rows, pred 11
- Hand label: **duplicate rows**. missing DISTINCT

## #716 · cre_Doc_and_collections · rule: duplicate rows

- Question: For the document subset named 'Best for 2000', what are the document ids in that subset?
- Gold: `SELECT DISTINCT T1.Document_Object_ID FROM Document_Subset_Members AS T1 JOIN Document_Subsets AS T2 ON T1.Document_Subset_ID =  T2.Document_Subset_ID WHERE T2.Document_Subset_Name = "Best for 2000";`
- Pred: `SELECT T1.Document_Object_ID FROM Document_Objects AS T1 JOIN Document_Subset_Members AS T2 ON T1.Document_Object_ID = T2.Document_Object_ID WHERE T2.Document_Subset_ID = (SELECT Document_Subset_ID FROM Document_Subsets WHERE Document_Subset_Name = "Best for 2000")`
- Rule detail: gold 1 rows, pred 2
- Hand label: **duplicate rows**. an extra join repeats a row; missing DISTINCT

## #739 · cre_Doc_and_collections · rule: invalid SQL

- Question: Which collection subset does collection name Best in? List collection subset name.
- Gold: `SELECT DISTINCT T1.Collection_Subset_Name FROM Collection_Subsets AS T1 JOIN Collection_Subset_Members AS T2 ON T1.Collection_Subset_ID =  T2.Collection_Subset_ID JOIN Collections AS T3 ON T2.Collection_ID =  T3.Collection_ID WHERE T3.Collection_Name = "Best";`
- Pred: `SELECT t1.collection_subset_name FROM collection_subsets AS t1 JOIN collection_subset_members AS t2 ON t1.collection_subset_id = t2.related_collection_subset_id WHERE t2.related_collection_id = ( SELECT min(collection_id) FROM collections WHERE collection_name = "Best" )`
- Error: OperationalError: no such column: t2.related_collection_subset_id
- Rule detail: unknown or ambiguous column
- Hand label: **invalid SQL**. invents related_ columns

## #825 · address_1 · rule: other

- Question: What is the average distance between Boston and all other cities.
- Gold: `SELECT avg(distance) FROM Direct_distance AS T1 JOIN City AS T2 ON T1.city1_code  =  T2.city_code WHERE T2.city_name  =  "Boston"`
- Pred: `SELECT avg(T1.distance) FROM direct_distance AS T1 JOIN city AS T2 ON T1.city1_code = T2.city_code WHERE T2.city_name != 'Boston'`
- Hand label: **wrong condition value**. != 'Boston' where the distance must start from Boston

## #837 · address_1 · rule: wrong join path

- Question: What is the first name and last name of the student living furthest to Linda Smith?
- Gold: `SELECT T3.Fname ,  T3.Lname FROM Direct_distance AS T1 JOIN Student AS T2 ON T1.city1_code  =  T2.city_code JOIN Student AS T3 ON T1.city2_code  =  T3.city_code WHERE T2.Fname  =  "Linda" AND T2.Lname  =  "Smith" ORDER BY distance DESC LIMIT 1`
- Pred: `SELECT T1.fname , T1.lname FROM STUDENT AS T1 JOIN CITY AS T2 ON T1.city_code = T2.city_code WHERE T2.latitude - 40 > ( SELECT max(T2.latitude - 40) FROM city AS T2 JOIN student AS T1 ON T1.city_code = T2.city_code WHERE T1.fname = 'Linda' AND T1.lname = 'Smith')`
- Rule detail: gold ['direct_distance', 'student'] pred ['city', 'student']
- Hand label: **wrong join path**. uses latitude instead of the Direct_distance table

## #898 · boat_1 · rule: wrong join path

- Question: How many reservations exist for each boat that has more than 1 reservation already?
- Gold: `SELECT bid ,  count(*) FROM Reserves GROUP BY bid HAVING count(*)  >  1`
- Pred: `SELECT count(*) , T2.name FROM reserves AS T1 JOIN boats AS T2 ON T1.bid = T2.bid GROUP BY T2.name HAVING count(*) > 1`
- Rule detail: gold ['reserves'] pred ['boats', 'reserves']
- Hand label: **wrong table or column**. DEFENSIBLE: the boat name instead of its id

## #982 · aan_1 · rule: wrong condition value

- Question: What are the titles and paper ids for papers which were affiliated with both Stanford and Columbia University?
- Gold: `SELECT T1.title ,  T1.paper_id FROM Paper AS T1 JOIN Author_list AS T2 ON T1.paper_id  =  T2.paper_id JOIN Affiliation AS T3 ON T2.affiliation_id  =  T3.affiliation_id WHERE T3.name LIKE "Stanford University" INTERSECT SELECT T1.title ,  T1.paper_id FROM Paper AS T1 JOIN Author_list AS T2 ON T1.paper_id  =  T2.paper_id JOIN Affiliation AS T3 ON T2.affiliation_id  =  T3.affiliation_id WHERE T3.name LIKE "Columbia University"`
- Pred: `SELECT t1.title , t1.paper_id FROM Paper AS t1 JOIN Author_list AS t2 ON t1.paper_id = t2.paper_id JOIN affiliation AS t3 ON t2.affiliation_id = t3.affiliation_id WHERE t3.name = 'Stanford' INTERSECT SELECT t1.title , t1.paper_id FROM Paper AS t1 JOIN Author_list AS t2 ON t1.paper_id = t2.paper_id JOIN affiliation AS t3 ON t2.affiliation_id = t3.affiliation_id WHERE t3.name = 'Columbia'`
- Rule detail: gold {'Stanford University': 1, 'Columbia University': 1} pred {'Stanford': 1, 'Columbia': 1}
- Hand label: **wrong condition value**. 'Stanford' for 'Stanford University' (the stored value)

## #991 · aan_1 · rule: duplicate rows

- Question: List all affiliations with ascending ordered number of papers.
- Gold: `SELECT T1.name FROM Affiliation AS T1 JOIN Author_list AS T2 ON T1.affiliation_id  =  T2.affiliation_id GROUP BY T1.affiliation_id ORDER BY count(*) DESC`
- Pred: `SELECT T1.name FROM affiliation AS T1 JOIN author_list AS T2 ON T1.affiliation_id = T2.affiliation_id GROUP BY T2.affiliation_id ORDER BY count(*) ASC`
- Rule detail: gold 2380 rows, pred 2380
- Hand label: **gold or metric issue**. the question asks for ascending order and the gold sorts descending; the prediction follows the question

## #1010 · aan_1 · rule: wrong join path

- Question: What are the 10 most cited papers, and how many citations did each have?
- Gold: `SELECT paper_id ,  count(*) FROM Citation GROUP BY cited_paper_id ORDER BY count(*) DESC LIMIT 10`
- Pred: `SELECT T1.title FROM Paper AS T1 JOIN Citation AS T2 ON T1.paper_id = T2.paper_id GROUP BY T1.paper_id ORDER BY count(*) DESC LIMIT 10`
- Rule detail: gold ['citation'] pred ['citation', 'paper']
- Hand label: **wrong join path**. counts citing papers instead of cited ones (the gold is also odd: it selects paper_id while grouping by cited_paper_id)

## #1037 · aan_1 · rule: invalid SQL

- Question: Find the id and title of the papers that are never cited by others.
- Gold: `SELECT paper_id ,  title FROM Paper WHERE paper_id NOT IN (SELECT cited_paper_id FROM Citation)`
- Pred: `SELECT paper_id , title FROM Paper EXCEPT SELECT T1.paper_id FROM Citation AS T1 JOIN Paper AS T2 ON T1.paper_id = T2.paper_id`
- Error: OperationalError: SELECTs to the left and right of EXCEPT do not have the same number of result columns
- Rule detail: other runtime error
- Hand label: **invalid SQL**. EXCEPT with two and one columns

## #1091 · conference · rule: invalid SQL

- Question: Find the name of the conferences that have the top 2 most number of attendants.
- Gold: `SELECT T1.conference_name FROM Conference AS T1 JOIN Conference_participation AS T2 ON T1.conference_id  =  T2.conference_id GROUP BY T2.conference_id ORDER BY count(*) DESC LIMIT 2`
- Pred: `SELECT conference_name FROM conference ORDER BY count(*) DESC LIMIT 2`
- Error: OperationalError: misuse of aggregate: count()
- Rule detail: other runtime error
- Hand label: **invalid SQL**. count(*) with no join or grouping

## #1095 · conference · rule: wrong join path

- Question: Find the name and location of the universities that did not have any staff participated in any conference in 2004.
- Gold: `SELECT T1.Institution_Name ,  T1.location FROM institution AS T1 JOIN staff AS T2 ON T1.institution_id  =  T2.institution_id WHERE T2.staff_id NOT IN (SELECT T4.staff_id FROM Conference AS T3 JOIN Conference_participation AS T4 ON T3.conference_id  =  T4.conference_id WHERE T3.year  =  2004)`
- Pred: `SELECT T1.institution_name , T1.location FROM institution AS T1 JOIN staff AS T2 ON T1.institution_id = T2.institution_id WHERE T2.name NOT IN (SELECT T3.name FROM staff AS T3 JOIN conference_participation AS T4 ON T3.staff_id = T4.staff_id WHERE T4.Conference_ID = 2004)`
- Rule detail: gold ['conference', 'conference_participation', 'institution', 'staff'] pred ['conference_participation', 'institution', 'staff']
- Hand label: **wrong join path**. compares Conference_ID with the year 2004 instead of joining Conference

## #1149 · pilot_1 · rule: invalid SQL

- Question: What are the names of pilots who have planes in both Austin and Boston?
- Gold: `SELECT T1.pilot_name FROM pilotskills AS T1 JOIN hangar AS T2 ON T1.plane_name  =  T2.plane_name WHERE T2.location  =  "Austin" INTERSECT SELECT T1.pilot_name FROM pilotskills AS T1 JOIN hangar AS T2 ON T1.plane_name  =  T2.plane_name WHERE T2.LOCATION  =  "Boston"`
- Pred: `SELECT DISTINCT T1.pilot_name FROM pilot_skills AS T1 JOIN hangar AS T2 ON T1.plane_name = T2.plane_name WHERE T2.location = 'Austin' INTERSECT SELECT DISTINCT T1.pilot_name FROM pilot_skills AS T1 JOIN hangar AS T2 ON T1.plane_name = T2.plane_name WHERE T2.location = 'Boston'`
- Error: OperationalError: no such table: pilot_skills
- Rule detail: unknown table
- Hand label: **invalid SQL**. writes pilot_skills for the table PilotSkills (underscore drift)

## #1172 · pilot_1 · rule: duplicate rows

- Question: Return the names of pilots who are older than any pilot who has flown Piper Cub, ordered alphabetically.
- Gold: `SELECT pilot_name FROM pilotskills WHERE age  >  (SELECT min(age) FROM pilotskills WHERE plane_name  =  'Piper Cub') ORDER BY pilot_name`
- Pred: `SELECT pilot_name FROM PilotSkills WHERE age > (SELECT max(age) FROM PilotSkills WHERE plane_name = 'Piper Cub') ORDER BY pilot_name`
- Rule detail: gold 12 rows, pred 8
- Hand label: **wrong aggregation or grouping**. DEFENSIBLE: 'older than any' read as older than all (max instead of min)

## #1217 · art_1 · rule: column order only

- Question: What is the first and last name of each distinct artists who made a sculpture before 1900?
- Gold: `SELECT DISTINCT T1.lname ,  T1.fname FROM artists AS T1 JOIN sculptures AS T2 ON T1.artistID  =  T2.sculptorID WHERE T2.year  <  1900`
- Pred: `SELECT DISTINCT T2.fname , T2.lname FROM sculptures AS T1 JOIN artists AS T2 ON T1.sculptorID = T2.artistID WHERE T1.year < 1900`
- Hand label: **column order only**. RIGHT under the official rule

## #1240 · art_1 · rule: wrong table or column

- Question: What is the birth year of the artist who created a painting in 1884 that is on canvas?
- Gold: `SELECT T1.birthYear FROM artists AS T1 JOIN paintings AS T2 ON T1.artistID  =  T2.painterID WHERE T2.year  =  1884 AND mediumOn  =  "canvas"`
- Pred: `SELECT T2.birthyear FROM paintings AS T1 JOIN artists AS T2 ON T1.painterid = T2.artistid WHERE T1.title = "The Persistence of Memory" AND T1.medium = "Oil on Canvas"`
- Rule detail: only gold ['mediumon', 'year'] only pred ['medium', 'title']
- Hand label: **wrong table or column**. medium for mediumOn, and an invented title condition

## #1253 · art_1 · rule: wrong join path

- Question: What is the unique id of every painter who had a medium oil painting displayed at gallery 240?
- Gold: `SELECT DISTINCT painterID FROM paintings WHERE medium  =  "oil" AND LOCATION  =  "Gallery 240"`
- Pred: `SELECT DISTINCT T1.painterID FROM paintings AS T1 JOIN artists AS T2 ON T1.painterID = T2.artistid WHERE T1.medium = "oil" AND T1.location = "gallery 240"`
- Rule detail: gold ['paintings'] pred ['artists', 'paintings']
- Hand label: **wrong condition value**. 'gallery 240' vs 'Gallery 240' (case)

## #1313 · art_1 · rule: wrong table or column

- Question: Where do you have paintings that were created before 1885 that are not on canvas?
- Gold: `SELECT DISTINCT LOCATION FROM paintings WHERE YEAR  <  1885 AND mediumOn != "canvas"`
- Pred: `SELECT DISTINCT LOCATION FROM paintings WHERE YEAR < 1885 AND medium != 'canvas'`
- Rule detail: only gold ['mediumon'] only pred ['medium']
- Hand label: **wrong table or column**. medium for mediumOn

## #1388 · country_language · rule: duplicate rows

- Question: Show the official languages sorted in descending order by the average overall scores among countries speaking them.
- Gold: `SELECT T3.name FROM countries AS T1 JOIN official_languages AS T2 ON T1.id  =  T2.country_id JOIN languages AS T3 ON T2.language_id  =  T3.id GROUP BY T3.id ORDER BY avg(T1.overall_score) DESC`
- Pred: `SELECT T1.name FROM languages AS T1 JOIN official_languages AS T2 ON T1.id = T2.language_id JOIN countries AS T3 ON T2.country_id = T3.id GROUP BY T2.language_id ORDER BY avg(T3.overall_score) DESC`
- Rule detail: gold 10 rows, pred 10
- Hand label: **gold or metric issue**. RIGHT: the same query; the order differs only between tied averages

## #1416 · real_estate_rentals · rule: wrong join path

- Question: In which cities are there any properties equipped with a swimming pool?
- Gold: `SELECT T2.town_city FROM Properties AS T1 JOIN Addresses AS T2 ON T1.property_address_id  =  T2.address_id JOIN Property_Features AS T3 ON T1.property_id  =  T3.property_id JOIN Features AS T4 ON T4.feature_id  =  T3.feature_id WHERE T4.feature_name  =  'swimming pool';`
- Pred: `SELECT T1.town_city FROM Addresses AS T1 JOIN Properties AS T2 ON T1.address_id = T2.property_address_id WHERE garage_yn = 'Y' GROUP BY T1.town_city HAVING count(*) > 0`
- Rule detail: gold ['addresses', 'features', 'properties', 'property_features'] pred ['addresses', 'properties']
- Hand label: **wrong join path**. uses garage_yn instead of the features tables

## #1447 · real_estate_rentals · rule: wrong join path

- Question: Count the number of properties with at least two features.
- Gold: `SELECT count(*) FROM Properties GROUP BY property_id HAVING count(*)  >= 2;`
- Pred: `SELECT count(*) FROM Properties AS T1 JOIN Property_Features AS T2 ON T1.property_id = T2.property_id GROUP BY T1.property_id HAVING count(*) >= 2`
- Rule detail: gold ['properties'] pred ['properties', 'property_features']; gold returns no rows
- Hand label: **gold or metric issue**. the gold never joins Property_Features and returns no rows; the prediction is a reasonable reading

## #1465 · real_estate_rentals · rule: wrong table or column

- Question: Return the full names of users who live in properties that they own.
- Gold: `SELECT first_name ,  middle_name ,  last_name FROM Properties AS T1 JOIN Users AS T2 ON T1.owner_user_id  =  T2.user_id WHERE T1.property_address_id  =  T2.user_address_id;`
- Pred: `SELECT T1.first_name , T1.middle_name , T1.last_name FROM Users AS T1 JOIN Properties AS T2 ON T1.user_id = T2.owner_user_id`
- Rule detail: only gold ['property_address_id', 'user_address_id'] only pred []
- Hand label: **wrong condition value**. drops the condition that the user lives at the property's address

## #1489 · bakery_1 · rule: wrong table or column

- Question: What is the cheapest cookie and its flavor?
- Gold: `SELECT id ,  flavor FROM goods WHERE food  =  "Cookie" ORDER BY price LIMIT 1`
- Pred: `SELECT Food , Flavor FROM goods ORDER BY Price LIMIT 1`
- Rule detail: only gold ['id'] only pred []
- Hand label: **wrong condition value**. drops food = 'Cookie' and returns the food instead of the id

## #1510 · bakery_1 · rule: other

- Question: What are the average, minimum and maximum prices for each food?
- Gold: `SELECT food ,  avg(price) ,  max(price) ,  min(price) FROM goods GROUP BY food`
- Pred: `SELECT avg(price) , min(price) , max(price) FROM goods GROUP BY Food`
- Hand label: **wrong table or column**. leaves out the food column

## #1546 · bakery_1 · rule: wrong aggregation or grouping

- Question: What is the receipt number with the latest date, and what is that date?
- Gold: `SELECT ReceiptNumber ,  date FROM receipts WHERE date  =  (SELECT date FROM receipts ORDER BY date DESC LIMIT 1)`
- Pred: `SELECT ReceiptNumber , max(Date) FROM receipts GROUP BY Date`
- Hand label: **wrong aggregation or grouping**. GROUP BY date with max() instead of the latest receipt

## #1556 · bakery_1 · rule: wrong table or column

- Question: What is the cheapest good with cheese flavor?
- Gold: `SELECT min(price) FROM goods WHERE flavor  =  "Cheese"`
- Pred: `SELECT Food FROM goods WHERE Flavor = 'Cheese' ORDER BY Price LIMIT 1`
- Rule detail: only gold [] only pred ['food']
- Hand label: **gold or metric issue**. DEFENSIBLE: the question asks for the good; the gold returns its price

## #1588 · bakery_1 · rule: invalid SQL

- Question: What are the ids of customers who spend more than 5 on average for each good?
- Gold: `SELECT T3.CustomerId FROM goods AS T1 JOIN items AS T2 ON T1.id  =  T2.item JOIN receipts AS T3 ON T2.receipt  =  T3.ReceiptNumber GROUP BY T3.CustomerId HAVING avg(T1.price)  >  5`
- Pred: `SELECT T1.id , T2.flavor FROM receipts AS T1 JOIN items AS T2 ON T1.receiptid = T2.receipt WHERE T1.customerid IN ( SELECT customerid FROM receipts GROUP BY customerid HAVING avg(price) > 5 )`
- Error: OperationalError: no such column: T1.id
- Rule detail: unknown or ambiguous column
- Hand label: **invalid SQL**. wrong aliases and a different question

## #1667 · institution_sports · rule: column order only

- Question: What are different types of affiliations of institutions and the corresponding number of institutions?
- Gold: `SELECT Affiliation ,  COUNT(*) FROM institution GROUP BY Affiliation`
- Pred: `SELECT count(*) , affiliation FROM institution GROUP BY affiliation`
- Hand label: **column order only**. RIGHT under the official rule

## #1694 · warehouse_1 · rule: column order only

- Question: What are the average and maximum values for each type of content in boxes?
- Gold: `SELECT avg(value) ,  max(value) ,  CONTENTS FROM boxes GROUP BY CONTENTS`
- Pred: `SELECT contents , avg(value) , max(value) FROM boxes GROUP BY contents`
- Hand label: **column order only**. RIGHT under the official rule

## #1731 · warehouse_1 · rule: wrong aggregation or grouping

- Question: Find the total value of boxes stored in the warehouse with the largest capacity.
- Gold: `SELECT sum(T1.value) FROM boxes AS T1 JOIN warehouses AS T2 ON T1.warehouse  =  T2.code ORDER BY T2.capacity DESC LIMIT 1`
- Pred: `SELECT sum(T1.value) FROM boxes AS T1 JOIN warehouses AS T2 ON T1.warehouse = T2.code WHERE T2.capacity = (SELECT max(capacity) FROM warehouses)`
- Hand label: **gold or metric issue**. RIGHT: sums the boxes of the largest warehouse; the gold sums every box and then applies LIMIT 1

## #1798 · university_rank · rule: invalid SQL

- Question: What is the total number of students enrolled in an university with a rank of 5 or below?
- Gold: `SELECT sum(enrollment) FROM University AS T1 JOIN Overall_ranking AS T2 ON T1.university_id  =  T2.university_id WHERE T2.rank  >=  5`
- Pred: `SELECT sum(enrollment) FROM university WHERE rank <= 5`
- Error: OperationalError: no such column: rank
- Rule detail: unknown or ambiguous column
- Hand label: **invalid SQL**. rank is in Overall_ranking, not University

## #1976 · book_press · rule: invalid SQL

- Question: Find the press whose yearly profit is more than 15 billion or whose monthly profit is more than 1 billion. Return the press names.
- Gold: `SELECT name FROM press WHERE Year_Profits_billion  >  15 OR Month_Profits_billion  >  1`
- Pred: `SELECT name FROM press WHERE YEAR_profit_billion > 15 OR month_profit_billion > 1`
- Error: OperationalError: no such column: YEAR_profit_billion
- Rule detail: unknown or ambiguous column
- Hand label: **invalid SQL**. writes YEAR_profit_billion for Year_Profits_billion

## #2100 · advertising_agencies · rule: duplicate rows

- Question: What are all meeting types and other details?
- Gold: `SELECT meeting_type ,  other_details FROM meetings`
- Pred: `SELECT DISTINCT meeting_type , other_details FROM Meetings`
- Rule detail: gold 15 rows, pred 6
- Hand label: **duplicate rows**. adds a DISTINCT the question does not ask for
