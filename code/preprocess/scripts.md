# 数据集预处理
## Amazon
cd /home/jingxin-wang/paper/explain_agent/code/preprocess
python amazon_prepare_data.py --dataset Industrial_and_Scientific

mkdir -p /home/jingxin-wang/paper/explain_agent/code/module2/data/Movies_and_TV
mkdir -p /home/jingxin-wang/paper/explain_agent/code/module3/data/Movies_and_TV
mkdir -p /home/jingxin-wang/paper/explain_agent/code/module6/explain/data/Movies_and_TV

cp /home/jingxin-wang/paper/explain_agent/code/preprocess/outputs/Movies_and_TV/history.csv \
   /home/jingxin-wang/paper/explain_agent/code/module2/data/Movies_and_TV/history.csv

cp /home/jingxin-wang/paper/explain_agent/code/preprocess/outputs/Movies_and_TV/meta_item.csv \
   /home/jingxin-wang/paper/explain_agent/code/module2/data/Movies_and_TV/meta_item.csv

cp /home/jingxin-wang/paper/explain_agent/code/preprocess/outputs/Movies_and_TV/all_review_no_line.csv \
   /home/jingxin-wang/paper/explain_agent/code/module2/data/Movies_and_TV/review.csv

cp /home/jingxin-wang/paper/explain_agent/code/preprocess/outputs/Movies_and_TV/meta_item.csv \
   /home/jingxin-wang/paper/explain_agent/code/module3/data/Movies_and_TV/meta_item.csv

cp /home/jingxin-wang/paper/explain_agent/code/preprocess/outputs/Movies_and_TV/all_review_no_line.csv \
   /home/jingxin-wang/paper/explain_agent/code/module3/data/Movies_and_TV/review.csv

cp /home/jingxin-wang/paper/explain_agent/code/preprocess/outputs/Movies_and_TV/history.csv \
   /home/jingxin-wang/paper/explain_agent/code/module6/explain/data/Movies_and_TV/history.csv

cp /home/jingxin-wang/paper/explain_agent/code/preprocess/outputs/Movies_and_TV/meta_item.csv \
   /home/jingxin-wang/paper/explain_agent/code/module6/explain/data/Movies_and_TV/meta_item.csv

cp /home/jingxin-wang/paper/explain_agent/code/preprocess/outputs/Movies_and_TV/all_review_no_line.csv \
   /home/jingxin-wang/paper/explain_agent/code/module6/explain/data/Movies_and_TV/review.csv

## TripAdvisor
cd /home/jingxin-wang/paper/explain_agent/code/preprocess
python tripadvisor_prepare_data.py

mkdir -p /home/jingxin-wang/paper/explain_agent/code/module2/data/TripAdvisor
mkdir -p /home/jingxin-wang/paper/explain_agent/code/module3/data/TripAdvisor
mkdir -p /home/jingxin-wang/paper/explain_agent/code/module6/explain/data/TripAdvisor

cp /home/jingxin-wang/paper/explain_agent/code/preprocess/outputs/TripAdvisor/history.csv \
   /home/jingxin-wang/paper/explain_agent/code/module2/data/TripAdvisor/history.csv

cp /home/jingxin-wang/paper/explain_agent/code/preprocess/outputs/TripAdvisor/meta_item.csv \
   /home/jingxin-wang/paper/explain_agent/code/module2/data/TripAdvisor/meta_item.csv

cp /home/jingxin-wang/paper/explain_agent/code/preprocess/outputs/TripAdvisor/all_review_no_line.csv \
   /home/jingxin-wang/paper/explain_agent/code/module2/data/TripAdvisor/review.csv

cp /home/jingxin-wang/paper/explain_agent/code/preprocess/outputs/TripAdvisor/meta_item.csv \
   /home/jingxin-wang/paper/explain_agent/code/module3/data/TripAdvisor/meta_item.csv

cp /home/jingxin-wang/paper/explain_agent/code/preprocess/outputs/TripAdvisor/all_review_no_line.csv \
   /home/jingxin-wang/paper/explain_agent/code/module3/data/TripAdvisor/review.csv

cp /home/jingxin-wang/paper/explain_agent/code/preprocess/outputs/TripAdvisor/history.csv \
   /home/jingxin-wang/paper/explain_agent/code/module6/explain/data/TripAdvisor/history.csv

cp /home/jingxin-wang/paper/explain_agent/code/preprocess/outputs/TripAdvisor/meta_item.csv \
   /home/jingxin-wang/paper/explain_agent/code/module6/explain/data/TripAdvisor/meta_item.csv

cp /home/jingxin-wang/paper/explain_agent/code/preprocess/outputs/TripAdvisor/all_review_no_line.csv \
   /home/jingxin-wang/paper/explain_agent/code/module6/explain/data/TripAdvisor/review.csv

## Yelp

cd /home/jingxin-wang/paper/explain_agent/code/preprocess

python yelp_prepare_data.py

mkdir -p /home/jingxin-wang/paper/explain_agent/code/module2/data/Yelp
mkdir -p /home/jingxin-wang/paper/explain_agent/code/module3/data/Yelp
mkdir -p /home/jingxin-wang/paper/explain_agent/code/module6/explain/data/Yelp

cp /home/jingxin-wang/paper/explain_agent/code/preprocess/outputs/Yelp/history.csv \
   /home/jingxin-wang/paper/explain_agent/code/module2/data/Yelp/history.csv

cp /home/jingxin-wang/paper/explain_agent/code/preprocess/outputs/Yelp/meta_item.csv \
   /home/jingxin-wang/paper/explain_agent/code/module2/data/Yelp/meta_item.csv

cp /home/jingxin-wang/paper/explain_agent/code/preprocess/outputs/Yelp/all_review_no_line.csv \
   /home/jingxin-wang/paper/explain_agent/code/module2/data/Yelp/review.csv

cp /home/jingxin-wang/paper/explain_agent/code/preprocess/outputs/Yelp/meta_item.csv \
   /home/jingxin-wang/paper/explain_agent/code/module3/data/Yelp/meta_item.csv

cp /home/jingxin-wang/paper/explain_agent/code/preprocess/outputs/Yelp/all_review_no_line.csv \
   /home/jingxin-wang/paper/explain_agent/code/module3/data/Yelp/review.csv

cp /home/jingxin-wang/paper/explain_agent/code/preprocess/outputs/Yelp/history.csv \
   /home/jingxin-wang/paper/explain_agent/code/module6/explain/data/Yelp/history.csv

cp /home/jingxin-wang/paper/explain_agent/code/preprocess/outputs/Yelp/meta_item.csv \
   /home/jingxin-wang/paper/explain_agent/code/module6/explain/data/Yelp/meta_item.csv

cp /home/jingxin-wang/paper/explain_agent/code/preprocess/outputs/Yelp/all_review_no_line.csv \
   /home/jingxin-wang/paper/explain_agent/code/module6/explain/data/Yelp/review.csv
