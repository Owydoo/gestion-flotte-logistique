-- Last known position of each truck (module Suivi / tracking).
create table tracking.truck_position (
    truck_id    varchar(64)      primary key,
    latitude    double precision not null,
    longitude   double precision not null,
    reported_at timestamptz      not null
);
