from modelscope.msdatasets import MsDataset
ds =  MsDataset.load('igiugo/campus', subset_name='default', split='train')
print(ds[0])