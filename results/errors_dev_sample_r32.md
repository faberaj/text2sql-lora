# Hand-read sample: 40 failures of r32_lr2e-4_e1_dev.jsonl (seed 0)

Rule and hand label agree on 34 of 40. DEFENSIBLE marks a prediction that a person could accept; RIGHT marks one that is correct.

## #66 · pets_1 · rule: invalid SQL

- Question: What is the first name of every student who has a dog but does not have a cat?
- Gold: `SELECT T1.fname ,  T1.age FROM student AS T1 JOIN has_pet AS T2 ON T1.stuid  =  T2.stuid JOIN pets AS T3 ON T3.petid  =  T2.petid WHERE T3.pettype  =  'dog' AND T1.stuid NOT IN (SELECT T1.stuid FROM student AS T1 JOIN has_pet AS T2 ON T1.stuid  =  T2.stuid JOIN pets AS T3 ON T3.petid  =  T2.petid WHERE T3.pettype  =  'cat')`
- Pred: `SELECT T1.fname FROM Student AS T1 JOIN Has_Pet AS T2 ON T1.StuID = T2.StuID WHERE T2.PetAge > 0 INTERSECT SELECT T1.fname FROM Student AS T1 JOIN Has_Pet AS T2 ON T1.StuID = T2.StuID WHERE T2.PetAge > 0 EXCEPT SELECT T1.fname FROM Student AS T1 JOIN Has_Pet AS T2 ON T1.StuID = T2.StuID WHERE T2.PetAge > 0 AND T2.PetType = 'Cat'`
- Error: OperationalError: no such column: T2.PetAge
- Rule detail: unknown or ambiguous column
- Hand label: **invalid SQL**. invents PetAge; the gold also returns an age column the question does not ask for

## #95 · car_1 · rule: invalid SQL

- Question: Which model of the car has the minimum horsepower?
- Gold: `SELECT T1.Model FROM CAR_NAMES AS T1 JOIN CARS_DATA AS T2 ON T1.MakeId  =  T2.Id ORDER BY T2.horsepower ASC LIMIT 1;`
- Pred: `SELECT T2.Model FROM cars_data AS T1 JOIN model_list AS T2 ON T1.Maker = T2.Maker ORDER BY T1.Horsepower LIMIT 1`
- Error: OperationalError: no such column: T1.Maker
- Rule detail: unknown or ambiguous column
- Hand label: **invalid SQL**. joins cars_data to model_list on a key that does not exist (join path)

## #101 · car_1 · rule: wrong aggregation or grouping

- Question: Find the make and production time of the cars that were produced in the earliest year?
- Gold: `SELECT T2.Make ,  T1.Year FROM CARS_DATA AS T1 JOIN CAR_NAMES AS T2 ON T1.Id  =  T2.MakeId WHERE T1.Year  =  (SELECT min(YEAR) FROM CARS_DATA);`
- Pred: `SELECT T1.Make , T2.Year FROM car_names AS T1 JOIN cars_data AS T2 ON T1.MakeId = T2.Id ORDER BY T2.year LIMIT 1`
- Hand label: **wrong aggregation or grouping**. LIMIT 1 instead of = min(): keeps one of the tied cars

## #115 · car_1 · rule: wrong join path

- Question: How many car models are produced in the usa?
- Gold: `SELECT count(*) FROM MODEL_LIST AS T1 JOIN CAR_MAKERS AS T2 ON T1.Maker  =  T2.Id JOIN COUNTRIES AS T3 ON T2.Country  =  T3.CountryId WHERE T3.CountryName  =  'usa';`
- Pred: `SELECT count(*) FROM car_makers AS T1 JOIN model_list AS T2 ON T1.id = T2.maker WHERE T1.country = 'USA'`
- Rule detail: gold ['car_makers', 'countries', 'model_list'] pred ['car_makers', 'model_list']
- Hand label: **wrong join path**. skips countries and compares a country id with 'USA'

## #121 · car_1 · rule: invalid SQL

- Question: What are all the makers and models?
- Gold: `SELECT Maker ,  Model FROM MODEL_LIST;`
- Pred: `SELECT maker , model FROM car_makers UNION SELECT maker , model FROM model_list`
- Error: OperationalError: no such column: model
- Rule detail: unknown or ambiguous column
- Hand label: **invalid SQL**. invents a UNION over car_makers, which has no model column

## #122 · car_1 · rule: wrong join path

- Question: What are the makers and models?
- Gold: `SELECT Maker ,  Model FROM MODEL_LIST;`
- Pred: `SELECT T1.Maker , T2.Model FROM car_makers AS T1 JOIN model_list AS T2 ON T1.id = T2.maker`
- Rule detail: gold ['model_list'] pred ['car_makers', 'model_list']
- Hand label: **wrong join path**. DEFENSIBLE: 'makers' can mean the maker's name; the gold returns the maker id

## #158 · car_1 · rule: wrong condition value

- Question: For a volvo model, how many cylinders does the version with least accelerate have?
- Gold: `SELECT T1.cylinders FROM CARS_DATA AS T1 JOIN CAR_NAMES AS T2 ON T1.Id  =  T2.MakeId WHERE T2.Model  =  'volvo' ORDER BY T1.accelerate ASC LIMIT 1;`
- Pred: `SELECT T1.Cylinders FROM cars_data AS T1 JOIN car_names AS T2 ON T1.id = T2.makeid WHERE T2.Model = 'Volvo' ORDER BY T1.Accelerate LIMIT 1`
- Rule detail: gold {'volvo': 1} pred {'Volvo': 1}
- Hand label: **wrong condition value**. 'Volvo' vs 'volvo': SQLite = is case-sensitive

## #162 · car_1 · rule: wrong join path

- Question: What is the number of countries with more than 2 car makers ?
- Gold: `select count(*) from countries as t1 join car_makers as t2 on t1.countryid  =  t2.country group by t1.countryid having count(*)  >  2`
- Pred: `SELECT count(DISTINCT countryname) FROM countries WHERE continent IN ( SELECT T1.continent FROM continents AS T1 JOIN car_makers AS T2 ON T1.contid = T2.country GROUP BY T2.country HAVING count(*) > 2 )`
- Rule detail: gold ['car_makers', 'countries'] pred ['car_makers', 'continents', 'countries']
- Hand label: **wrong join path**. goes through continents instead of counting makers per country

## #325 · cre_Doc_Template_Mgt · rule: wrong table or column

- Question: How many templates have template type code CV?
- Gold: `SELECT count(*) FROM Templates WHERE template_type_code  =  "CV"`
- Pred: `SELECT count(*) FROM Ref_Template_Types WHERE Template_Type_Code = "CV"`
- Rule detail: gold ['templates'] pred ['ref_template_types']
- Hand label: **wrong table or column**. counts in Ref_Template_Types instead of Templates

## #344 · cre_Doc_Template_Mgt · rule: wrong join path

- Question: Return the code of the template type that is most commonly used in documents.
- Gold: `SELECT T1.template_type_code FROM Templates AS T1 JOIN Documents AS T2 ON T1.template_id  =  T2.template_id GROUP BY T1.template_type_code ORDER BY count(*) DESC LIMIT 1`
- Pred: `SELECT T1.Template_Type_Code FROM Ref_Template_Types AS T1 JOIN Documents AS T2 ON T1.Template_Type_Code = T2.Template_ID GROUP BY T1.Template_Type_Code ORDER BY COUNT(*) DESC LIMIT 1`
- Rule detail: gold ['documents', 'templates'] pred ['documents', 'ref_template_types']
- Hand label: **wrong join path**. joins template types to documents on unrelated keys

## #420 · museum_visit · rule: wrong aggregation or grouping

- Question: What are the id, name and membership level of visitors who have spent the largest amount of money in total in all museum tickets?
- Gold: `SELECT t2.visitor_id ,  t1.name ,  t1.Level_of_membership FROM visitor AS t1 JOIN visit AS t2 ON t1.id  =  t2.visitor_id GROUP BY t2.visitor_id ORDER BY sum(t2.Total_spent) DESC LIMIT 1`
- Pred: `SELECT T1.id , T1.name , T1.level_of_membership FROM visitor AS T1 JOIN visit AS T2 ON T1.id = T2.visitor_id GROUP BY T1.id ORDER BY sum(T2.total_spent) DESC LIMIT 1`
- Hand label: **gold or metric issue**. RIGHT: the same ids, but the gold returns visit.visitor_id stored as text and the prediction visitor.id as integer

## #446 · wta_1 · rule: invalid SQL

- Question: What are the names of tournaments that have more than 10 matches?
- Gold: `SELECT tourney_name FROM matches GROUP BY tourney_name HAVING count(*)  >  10`
- Pred: `SELECT T2.tournament_name FROM matches AS T1 JOIN tournaments AS T2 ON T1.tournament_id = T2.tournament_id GROUP BY T2.tournament_name HAVING count(*) > 10`
- Error: OperationalError: no such table: tournaments
- Rule detail: unknown table
- Hand label: **invalid SQL**. invents a tournaments table

## #448 · wta_1 · rule: wrong join path

- Question: What are the names of players who won in both 2013 and 2016?
- Gold: `SELECT winner_name FROM matches WHERE YEAR  =  2013 INTERSECT SELECT winner_name FROM matches WHERE YEAR  =  2016`
- Pred: `SELECT T1.first_name , T1.last_name FROM players AS T1 JOIN matches AS T2 ON T1.player_id = T2.winner_id WHERE YEAR = 2013 INTERSECT SELECT T1.first_name , T1.last_name FROM players AS T1 JOIN matches AS T2 ON T1.player_id = T2.winner_id WHERE YEAR = 2016`
- Rule detail: gold ['matches'] pred ['matches', 'players']
- Hand label: **wrong table or column**. DEFENSIBLE: returns first and last name instead of winner_name

## #466 · wta_1 · rule: invalid SQL

- Question: What is the name of the winner with the most rank points who participated in the Australian Open tournament?
- Gold: `SELECT winner_name FROM matches WHERE tourney_name  =  'Australian Open' ORDER BY winner_rank_points DESC LIMIT 1`
- Pred: `SELECT T1.winner_name FROM matches AS T1 JOIN players AS T2 ON T1.winner_id = T2.player_id WHERE T1.tournament_name = 'Australian Open' ORDER BY T2.ranking_points DESC LIMIT 1`
- Error: OperationalError: no such column: T1.tournament_name
- Rule detail: unknown or ambiguous column
- Hand label: **invalid SQL**. invents tournament_name (the column is tourney_name)

## #487 · wta_1 · rule: invalid SQL

- Question: Find the first name, country code and birth date of the winner who has the highest rank points in all matches.
- Gold: `SELECT T1.first_name ,  T1.country_code ,  T1.birth_date FROM players AS T1 JOIN matches AS T2 ON T1.player_id  =  T2.winner_id ORDER BY T2.winner_rank_points DESC LIMIT 1`
- Pred: `SELECT T1.first_name , T1.country_code , T1.birth_date FROM players AS T1 JOIN matches AS T2 ON T1.player_id = T2.winner_id ORDER BY T2.ranking_points DESC LIMIT 1`
- Error: OperationalError: no such column: T2.ranking_points
- Rule detail: unknown or ambiguous column
- Hand label: **invalid SQL**. invents ranking_points (the column is winner_rank_points)

## #496 · battle_death · rule: invalid SQL

- Question: What are the death and injury situations caused by the ship with tonnage 't'?
- Gold: `SELECT T1.killed ,  T1.injured FROM death AS T1 JOIN ship AS t2 ON T1.caused_by_ship_id  =  T2.id WHERE T2.tonnage  =  't'`
- Pred: `SELECT T1.note , T2.killed , T2.injured FROM ship AS T1 JOIN death AS T2 ON T1.id = T2.caused_by_ship_id WHERE T1.tonnage = 't'`
- Error: OperationalError: no such column: T1.note
- Rule detail: unknown or ambiguous column
- Hand label: **invalid SQL**. adds an invented note column

## #511 · student_transcripts_tracking · rule: wrong condition value

- Question: How is the math course described?
- Gold: `SELECT course_description FROM Courses WHERE course_name  =  'math'`
- Pred: `SELECT course_description FROM Courses WHERE course_name = "Math"`
- Rule detail: gold {'math': 1} pred {'Math': 1}
- Hand label: **wrong condition value**. 'Math' vs 'math' (case)

## #541 · student_transcripts_tracking · rule: other

- Question: Which student has enrolled for the most times in any program? List the id, first name, middle name, last name, the number of enrollments and student id.
- Gold: `SELECT T1.student_id ,  T1.first_name ,  T1.middle_name ,  T1.last_name ,  count(*) ,  T1.student_id FROM Students AS T1 JOIN Student_Enrolment AS T2 ON T1.student_id  =  T2.student_id GROUP BY T1.student_id ORDER BY count(*) DESC LIMIT 1`
- Pred: `SELECT T1.student_id , T1.first_name , T1.middle_name , T1.last_name , count(*) FROM Students AS T1 JOIN Student_Enrolment AS T2 ON T1.student_id = T2.student_id GROUP BY T1.student_id ORDER BY count(*) DESC LIMIT 1`
- Hand label: **other**. DEFENSIBLE: the question lists student id twice and the gold repeats the column

## #575 · student_transcripts_tracking · rule: invalid SQL

- Question: Find the semester when both Master students and Bachelor students got enrolled in.
- Gold: `SELECT DISTINCT T2.semester_id FROM Degree_Programs AS T1 JOIN Student_Enrolment AS T2 ON T1.degree_program_id  =  T2.degree_program_id WHERE degree_summary_name  =  'Master' INTERSECT SELECT DISTINCT T2.semester_id FROM Degree_Programs AS T1 JOIN Student_Enrolment AS T2 ON T1.degree_program_id  =  T2.degree_program_id WHERE degree_summary_name  =  'Bachelor'`
- Pred: `SELECT T1.semester_name FROM semesters AS T1 JOIN student_enrolment AS T2 ON T1.semester_id = T2.semester_id WHERE T2.degree_program_id IN ( SELECT T3.degree_program_id FROM degree_programs AS T3 JOIN courses AS T4 ON T3.department_id = T4.course_id JOIN sections AS T5 ON T4.course_id = T5.course_id JOIN students AS T6 ON T5.section_id = T6.student_id WHERE T6.first_name = "Master" AND T6.last_name = "Student" UNION SELECT T3.semester_id FROM degree_programs AS T3 JOIN courses AS T4 ON T3.department_id = T4.course_id JOIN sections AS T5 ON T4.course_id = T5.course_id JOIN students AS T6 ON T5.section_id = T6.student_id WHERE T6.first_name = "Bachelor" AND T6.last_name = "Student" ) GROUP BY T1.semester_name HAVING count(*) >= 2`
- Error: OperationalError: no such column: T3.semester_id
- Rule detail: unknown or ambiguous column
- Hand label: **invalid SQL**. wrong logic throughout and a wrong alias

## #578 · student_transcripts_tracking · rule: wrong join path

- Question: What are the different addresses that have students living there?
- Gold: `SELECT count(DISTINCT current_address_id) FROM Students`
- Pred: `SELECT DISTINCT T1.line_1 FROM Addresses AS T1 JOIN Students AS T2 ON T1.address_id = T2.current_address_id`
- Rule detail: gold ['students'] pred ['addresses', 'students']
- Hand label: **gold or metric issue**. the question asks for the addresses; the gold returns a count

## #646 · tvshow · rule: invalid SQL

- Question: What are the package options of all tv channels that are not playing any cartoons directed by Ben Jones?
- Gold: `SELECT package_option FROM TV_Channel WHERE id NOT IN (SELECT channel FROM cartoon WHERE directed_by  =  'Ben Jones')`
- Pred: `SELECT Package_Option FROM TV_channel WHERE id NOT IN ( SELECT channel FROM Cartoon AS T1 JOIN Cartoons_directed_by_ben_jones AS T2 ON T1.id = T2.channel )`
- Error: OperationalError: no such table: Cartoons_directed_by_ben_jones
- Rule detail: unknown table
- Hand label: **invalid SQL**. invents a table named after the question

## #716 · world_1 · rule: column order only

- Question: What are the region and population of Angola?
- Gold: `SELECT Population ,  Region FROM country WHERE Name  =  "Angola"`
- Pred: `SELECT Region , Population FROM country WHERE Name = "Angola"`
- Hand label: **column order only**. RIGHT under the official rule

## #735 · world_1 · rule: wrong table or column

- Question: How many different forms of governments are there in Africa?
- Gold: `SELECT count(DISTINCT GovernmentForm) FROM country WHERE Continent  =  "Africa"`
- Pred: `SELECT count(DISTINCT GovernmentForm) FROM country WHERE Region = "Africa"`
- Rule detail: only gold ['continent'] only pred ['region']
- Hand label: **wrong table or column**. Region instead of Continent

## #748 · world_1 · rule: wrong table or column

- Question: What are the names of nations where both English and French are official languages?
- Gold: `SELECT T1.Name FROM country AS T1 JOIN countrylanguage AS T2 ON T1.Code  =  T2.CountryCode WHERE T2.Language  =  "English" AND T2.IsOfficial  =  "T" INTERSECT SELECT T1.Name FROM country AS T1 JOIN countrylanguage AS T2 ON T1.Code  =  T2.CountryCode WHERE T2.Language  =  "French" AND T2.IsOfficial  =  "T"`
- Pred: `SELECT T1.Name FROM country AS T1 JOIN countrylanguage AS T2 ON T1.Code = T2.CountryCode WHERE T2.Language = "English" INTERSECT SELECT T1.Name FROM country AS T1 JOIN countrylanguage AS T2 ON T1.Code = T2.CountryCode WHERE T2.Language = "French"`
- Rule detail: only gold ['isofficial'] only pred []
- Hand label: **wrong condition value**. drops the IsOfficial = 'T' condition

## #754 · world_1 · rule: wrong table or column

- Question: What are the countries where either English or Dutch is the official language ?
- Gold: `select t1.name from country as t1 join countrylanguage as t2 on t1.code  =  t2.countrycode where t2.language  =  "english" and isofficial  =  "t" union select t1.name from country as t1 join countrylanguage as t2 on t1.code  =  t2.countrycode where t2.language  =  "dutch" and isofficial  =  "t"`
- Pred: `SELECT DISTINCT T1.name FROM country AS T1 JOIN countrylanguage AS T2 ON T1.code = T2.countrycode WHERE T2.language = 'English' OR T2.language = 'Dutch'`
- Rule detail: only gold ['isofficial'] only pred []; gold returns no rows
- Hand label: **gold or metric issue**. the gold compares with 'english' in lower case and returns no rows

## #772 · world_1 · rule: wrong table or column

- Question: What are the countries that have greater surface area than any country in Europe?
- Gold: `SELECT Name FROM country WHERE SurfaceArea  >  (SELECT min(SurfaceArea) FROM country WHERE Continent  =  "Europe")`
- Pred: `SELECT name FROM country WHERE SurfaceArea > ( SELECT max(SurfaceArea) FROM country WHERE Region = 'Europe' )`
- Rule detail: only gold ['continent'] only pred ['region']
- Hand label: **wrong table or column**. Region instead of Continent; 'any' read as max

## #777 · world_1 · rule: wrong aggregation or grouping

- Question: What are the Asian countries which have a population larger than that of any country in Africa?
- Gold: `SELECT Name FROM country WHERE Continent  =  "Asia"  AND population  >  (SELECT min(population) FROM country WHERE Continent  =  "Africa")`
- Pred: `SELECT name FROM country WHERE continent = 'Asia' AND Population > ( SELECT max(Population) FROM country WHERE Continent = 'Africa' )`
- Hand label: **wrong aggregation or grouping**. DEFENSIBLE: 'larger than any' read as larger than all (max instead of min)

## #781 · world_1 · rule: duplicate rows

- Question: Give the country codes for countries in which people speak langauges that are not English.
- Gold: `SELECT DISTINCT CountryCode FROM countrylanguage WHERE LANGUAGE != "English"`
- Pred: `SELECT CountryCode FROM countrylanguage WHERE Language != 'English'`
- Rule detail: gold 223 rows, pred 924
- Hand label: **duplicate rows**. missing DISTINCT

## #792 · world_1 · rule: column order only

- Question: Return the country name and the numbers of languages spoken for each country that speaks at least 3 languages.
- Gold: `SELECT COUNT(T2.Language) ,  T1.Name FROM country AS T1 JOIN countrylanguage AS T2 ON T1.Code  =  T2.CountryCode GROUP BY T1.Name HAVING COUNT(*)  >  2`
- Pred: `SELECT T1.name , count(*) FROM country AS T1 JOIN countrylanguage AS T2 ON T1.code = T2.countrycode GROUP BY T1.name HAVING count(*) >= 3`
- Hand label: **column order only**. RIGHT under the official rule

## #797 · world_1 · rule: wrong aggregation or grouping

- Question: What are the different government forms and what is the total population of each for government forms that have an average life expectancy greater than 72?
- Gold: `SELECT sum(Population) ,  GovernmentForm FROM country GROUP BY GovernmentForm HAVING avg(LifeExpectancy)  >  72`
- Pred: `SELECT GovernmentForm , sum(Population) FROM country WHERE LifeExpectancy > 72 GROUP BY GovernmentForm`
- Hand label: **wrong aggregation or grouping**. filters rows with WHERE instead of HAVING avg()

## #803 · world_1 · rule: wrong table or column

- Question: Return the names of the 3 most populated countries.
- Gold: `SELECT Name FROM country ORDER BY Population DESC LIMIT 3`
- Pred: `SELECT name FROM city ORDER BY population DESC LIMIT 3`
- Rule detail: gold ['country'] pred ['city']
- Hand label: **wrong table or column**. city instead of country

## #817 · world_1 · rule: wrong aggregation or grouping

- Question: What are the country codes of the different countries, and what are the languages spoken by the greatest percentage of people for each?
- Gold: `SELECT LANGUAGE ,  CountryCode ,  max(Percentage) FROM countrylanguage GROUP BY CountryCode`
- Pred: `SELECT CountryCode , Language FROM countrylanguage ORDER BY Percentage DESC LIMIT 1`
- Hand label: **wrong aggregation or grouping**. one global row instead of one per country

## #876 · network_1 · rule: column order only

- Question: Show the number of high schoolers for each grade.
- Gold: `SELECT grade ,  count(*) FROM Highschooler GROUP BY grade`
- Pred: `SELECT count(*) , grade FROM Highschooler GROUP BY grade`
- Hand label: **column order only**. RIGHT under the official rule

## #886 · network_1 · rule: wrong table or column

- Question: What is the name of the high schooler who has the greatest number of friends?
- Gold: `SELECT T2.name FROM Friend AS T1 JOIN Highschooler AS T2 ON T1.student_id  =  T2.id GROUP BY T1.student_id ORDER BY count(*) DESC LIMIT 1`
- Pred: `SELECT T1.name FROM Highschooler AS T1 JOIN Friend AS T2 ON T1.id = T2.student_id GROUP BY T2.friend_id ORDER BY count(*) DESC LIMIT 1`
- Rule detail: only gold [] only pred ['friend_id']
- Hand label: **wrong table or column**. groups by friend_id instead of student_id

## #892 · network_1 · rule: wrong table or column

- Question: How many friends does the high school student Kyle have?
- Gold: `SELECT count(*) FROM Friend AS T1 JOIN Highschooler AS T2 ON T1.student_id  =  T2.id WHERE T2.name  =  "Kyle"`
- Pred: `SELECT count(*) FROM Friend AS T1 JOIN Highschooler AS T2 ON T1.friend_id = T2.id WHERE T2.name = "Kyle"`
- Rule detail: only gold ['student_id'] only pred ['friend_id']
- Hand label: **wrong table or column**. friend_id instead of student_id

## #924 · dog_kennels · rule: wrong condition value

- Question: Which dogs have not cost their owner more than 1000 for treatment ? List the dog names .
- Gold: `select name from dogs where dog_id not in ( select dog_id from treatments group by dog_id having sum(cost_of_treatment)  >  1000 )`
- Pred: `SELECT T1.name FROM Dogs AS T1 JOIN Treatments AS T2 ON T1.dog_id = T2.dog_id GROUP BY T1.dog_id HAVING sum(T2.cost_of_treatment) <= 1000`
- Rule detail: gold {'1000': 2} pred {'1000': 1}
- Hand label: **wrong join path**. inner join drops dogs with no treatment; the gold keeps them with NOT IN

## #948 · dog_kennels · rule: invalid SQL

- Question: List the cost of each treatment and the corresponding treatment type description.
- Gold: `SELECT T1.cost_of_treatment ,  T2.treatment_type_description FROM Treatments AS T1 JOIN treatment_types AS T2 ON T1.treatment_type_code  =  T2.treatment_type_code`
- Pred: `SELECT T3.cost_of_treatment , T2.treatment_type_description FROM treatments AS T1 JOIN treatment_types AS T2 ON T1.treatment_type_code = T2.treatment_type_code JOIN dogs AS T3 ON T1.dog_id = T3.dog_id`
- Error: OperationalError: no such column: T3.cost_of_treatment
- Rule detail: unknown or ambiguous column
- Hand label: **invalid SQL**. an extra join and a wrong alias

## #954 · dog_kennels · rule: invalid SQL

- Question: List the names of the dogs of the rarest breed and the treatment dates of them.
- Gold: `SELECT T1.name ,  T2.date_of_treatment FROM Dogs AS T1 JOIN Treatments AS T2 ON T1.dog_id  =  T2.dog_id WHERE T1.breed_code  =  ( SELECT breed_code FROM Dogs GROUP BY breed_code ORDER BY count(*) ASC LIMIT 1 )`
- Pred: `SELECT T1.name , T3.date_of_treatment FROM Dogs AS T1 JOIN Treatments AS T2 ON T1.dog_id = T2.dog_id JOIN Treatment_Types AS T3 ON T2.treatment_type_code = T3.treatment_type_code JOIN Breeds AS T4 ON T1.breed_code = T4.breed_code WHERE T4.breed_name = ( SELECT T4.breed_name FROM Breeds AS T4 GROUP BY T4.breed_name ORDER BY count(*) DESC LIMIT 1 )`
- Error: OperationalError: no such column: T3.date_of_treatment
- Rule detail: unknown or ambiguous column
- Hand label: **invalid SQL**. invented column, and DESC where 'rarest' needs ASC

## #958 · dog_kennels · rule: duplicate rows

- Question: What are the arriving date and the departing date of the dogs who have gone through a treatment?
- Gold: `SELECT DISTINCT T1.date_arrived ,  T1.date_departed FROM Dogs AS T1 JOIN Treatments AS T2 ON T1.dog_id  =  T2.dog_id`
- Pred: `SELECT T1.date_arrived , T1.date_departed FROM Dogs AS T1 JOIN Treatments AS T2 ON T1.dog_id = T2.dog_id`
- Rule detail: gold 9 rows, pred 15
- Hand label: **duplicate rows**. missing DISTINCT

## #999 · dog_kennels · rule: duplicate rows

- Question: What are each professional's first name and description of the treatment they have performed?
- Gold: `SELECT DISTINCT T1.first_name ,  T3.treatment_type_description FROM professionals AS T1 JOIN Treatments AS T2 ON T1.professional_id  =  T2.professional_id JOIN Treatment_types AS T3 ON T2.treatment_type_code  =  T3.treatment_type_code`
- Pred: `SELECT T1.first_name , T3.treatment_type_description FROM professionals AS T1 JOIN treatments AS T2 ON T1.professional_id = T2.professional_id JOIN treatment_types AS T3 ON T2.treatment_type_code = T3.treatment_type_code`
- Rule detail: gold 12 rows, pred 15
- Hand label: **duplicate rows**. missing DISTINCT
