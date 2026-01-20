import sys
import clr
import logging
from typing import Union
from functools import partialmethod
import pandas as pd
from pathlib import Path
import re

plexos_api_folder_dir = f'C:/Program Files/Energy Exemplar/PLEXOS 11.0 API'

sys.path.append(plexos_api_folder_dir)
clr.AddReference('PLEXOS_NET.Core')
clr.AddReference('EEUTILITY')
clr.AddReference('EnergyExemplar.PLEXOS.Utility')

from PLEXOS_NET.Core import DatabaseCore, PLEXOSConnect
from EEUTILITY.Enums import *
from EnergyExemplar.PLEXOS.Utility.Enums import *


class Plexos(object):

    def __init__(self, xml_path):

        self.CLASS_NAMES = {}
        self.SYSTEM_COLLECTION_NAMES = {}

        self.default_xml_path=xml_path
        
    def print_enums1(self):
        import EEUTILITY.Enums as Enums1
        enums = [i for i in dir(Enums1) if not i.startswith('__')]
        for e in enums:
            print(e)
        return enums
    
    def print_enums2(self):
        import EnergyExemplar.PLEXOS.Utility.Enums as Enums2
        enums = [i for i in dir(Enums2) if not i.startswith('__')]
        for e in enums:
            print(e)
        return enums
    
    def print_all_classes(self):
        enums = [i for i in dir(ClassEnum) if not i.startswith('__')]
        for e in enums:
            print(e)
        return enums
    
    def print_all_collections(self):
        enums = [i for i in dir(CollectionEnum) if not i.startswith('__')]
        for e in enums:
            print(e)
        return enums
    
    def create_database(self, output_xml_path=None):

        if output_xml_path is None:
            output_xml_path = self.default_xml_path

        db = DatabaseCore()
        db.DisplayAlerts = False
        if Path(output_xml_path).exists():
            Path(output_xml_path).unlink()

        ''' Boolean NewEmptyDatabase(String filePath, Boolean overwrite[ = False]) '''
        db.NewEmptyDatabase(output_xml_path, True)

        ''' Void Connection(String strFile) ''' 
        
        db.Connection(output_xml_path)
        setattr(Plexos, 'database', db)

        if len(self.CLASS_NAMES) == 0 or len(self.SYSTEM_COLLECTION_NAMES) == 0:
            Plexos.cache_classes(self)

    def modify_database(self, input_xml_path=None):

        if input_xml_path is None:
            input_xml_path = self.default_xml_path

        db = DatabaseCore()
        db.DisplayAlerts = False
        
        db.Connection(input_xml_path)
        setattr(Plexos, 'database', db)

        if len(self.CLASS_NAMES) == 0 or len(self.SYSTEM_COLLECTION_NAMES) == 0:
            Plexos.cache_classes(self)

    def cache_classes(self):

        db = self.database

        rs1 = db.GetData("t_class", None)[0]
        while rs1.EOF == False:
            self.CLASS_NAMES[rs1["class_id"]] = rs1["name"]
            rs1.MoveNext()
        rs1.Close()

        rs2 = db.GetData("t_collection", None)[0]
        while rs2.EOF == False:
            if rs2["parent_class_id"] == 1:
                self.SYSTEM_COLLECTION_NAMES[rs2["child_class_id"]] = rs2["name"]
            rs2.MoveNext()
        rs2.Close()

    def add_property(self,
                     # 理念
                     parent_class_id=None,  # Int32 nClassId
                     child_class_id=None,  # Int32 nClassId
                     collection_id=None,  # CollectionEnum nCollectionId
                     # 实体
                     parent_name=None,  # String strParent
                     child_name=None,  # String strChild
                     # 性质
                     property_name=None,  # String strPropertyName
                     property_value=None,  # Double Value
                     category='',  # String strCategory
                     band_id=1,
                     date_from=None,  # Object DateFrom
                     date_to=None,  # Object DateTo
                     variable=None,  # Object Variable
                     datafile=None,  # Object DataFile
                     pattern=None,  # Object Pattern
                     scenario=None,  # Object Scenario
                     action=0,  # Object Action
                     period_type_id=PeriodEnum.Interval  # PeriodEnum PeriodTypeId
                     ):
        
        db = self.database
        
        # 从子类下，又区分出范畴
        ''' Int32 AddCategory(Int32 nClassId, String strCategory) '''
        cats = db.GetCategories(int(child_class_id))
        if len(category) > 0:  # 不是 ''
            if cats is None or category not in cats:  # 该范畴尚不存在
                db.AddCategory(int(child_class_id), category)

        # 在子类下，创建实体
        '''
        Int32 AddObject(
            String strName,
            Int32 nClassId,
            Boolean bAddSystemMembership,
            String strCategory[ = None],
            String strDescription[ = None]
            )
        '''
        objs = db.GetObjects(int(child_class_id))
        if objs is None or child_name not in objs:
            db.AddObject(child_name, int(child_class_id), True, category, 'autoplexos')

        '''
        Int32 GetMembershipID(
            CollectionEnum nCollectionId,
            String strParent,
            String strChild
            )
        '''
        mem_id = db.GetMembershipID(int(collection_id), parent_name, child_name)
        '''
        Int32 PropertyName2EnumId(
            String strParentClassName,
            String strChildClassName,
            String strCollectionName,
            String strPropertyName
            )
        '''
        enum_id = db.PropertyName2EnumId(
            self.CLASS_NAMES[int(parent_class_id)],
            self.CLASS_NAMES[int(child_class_id)],
            self.SYSTEM_COLLECTION_NAMES[int(child_class_id)],
            property_name
        )

        db.AddProperty(
            mem_id,  # Int32 MembershipId
            enum_id,  # Int32 EnumId
            band_id,  # Int32 BandId
            property_value,  # Double Value
            date_from,  # Object DateFrom
            date_to,  # Object DateTo
            variable,  # Object Variable
            datafile,  # Object DataFile
            pattern,  # Object Pattern
            scenario,  # Object Scenario
            action,  # Object Action
            period_type_id,  # PeriodEnum PeriodTypeId
            )
        setattr(Plexos, 'database', db)
    


    def add_membership(
            self,
            collection_id=None,  # # CollectionEnum nCollectionId
            parent_name=None,  # String strParent
            child_name=None,  # String strChild
    ):
        self.database.AddMembership(int(collection_id), parent_name, child_name)

    def add_object(
        self,
        object_name=None,  # String strName, child
        class_id=None, # Int32 nClassId, child
        add_system_membership=None,  # Boolean bAddSystemMembership,
        category=None,  # String strCategory[ = None],
        description=None,  # String strDescription[ = None]
    ):
        self.database.AddObject(object_name, int(class_id), add_system_membership, category, description)

    @staticmethod
    def load_df(input_df_path: Union[str, pd.DataFrame]):
        if isinstance(input_df_path, str):
            suffix = Path(input_df_path).suffix
            if suffix[1: ] == 'csv':
                return pd.read_csv(input_df_path)
            elif suffix[1: ] in ['xlsx', 'xls']:
                return pd.read_excel(input_df_path)
            else:
                raise Exception("文件格式错误")
        else:
            return input_df_path
        
    def add_properties_from_pandas(
            self,
            input_df_path: Union[str, pd.DataFrame],
            parent_class_id,  # Int32 nClassId
            child_class_id,  # Int32 nClassId
            collection_id,  # CollectionEnum nCollectionId
            parent_name,  # String strParent
            default_category_colname='Category',
            default_name_colname='Name',
            default_province_colname='Province',
            datafile_dir=None,
            ):

        df = Plexos.load_df(input_df_path)
        
        sps = [default_name_colname, default_category_colname, default_province_colname]
        properties = [i for i in df.columns if i not in sps]
        
        if not default_category_colname in df.columns:
            category = ''
            use_df_value = False
        else:
            use_df_value = True

        for _, row in df.iterrows():
            for prop in properties:
                if use_df_value:
                    category = str(row[default_category_colname])
                if datafile_dir is not None:
                    datafile = f"{datafile_dir}/{str(row[default_name_colname])}.csv"
                else:
                    datafile = None
                Plexos.add_property(
                    self,
                    parent_class_id=int(parent_class_id),  # Int32 nClassId
                    child_class_id=int(child_class_id),  # Int32 nClassId
                    collection_id=int(collection_id),  # CollectionEnum nCollectionId
                    parent_name=str(parent_name),  # String strParent
                    child_name=str(row[default_name_colname]),  # String strChild
                    property_name=str(prop),  # String strPropertyName
                    property_value=row[prop],  # Double Value
                    category=category,  # String strCategory
                    band_id=1, # Int32 BandId
                    datafile=datafile,
                )

    add_regions_from_pandas = partialmethod(
        add_properties_from_pandas,
        parent_class_id=ClassEnum.System,
        child_class_id=ClassEnum.Region,
        collection_id=CollectionEnum.SystemRegions,
        parent_name='System',
        default_category_colname='Category',
        default_name_colname='Name',
        datafile_dir='E:/loads',
    )

    add_nodes_from_pandas = partialmethod(
        add_properties_from_pandas,
        parent_class_id=ClassEnum.System,
        child_class_id=ClassEnum.Node,
        collection_id=CollectionEnum.SystemNodes,
        parent_name='System',
        default_category_colname='Category',
        default_name_colname='Name',
    )
    
    add_generators_from_pandas = partialmethod(
        add_properties_from_pandas,
        parent_class_id=ClassEnum.System,
        child_class_id=ClassEnum.Generator,
        collection_id=CollectionEnum.SystemGenerators,
        parent_name='System',
        default_category_colname='Category',
        default_name_colname='Name',
    )

    add_elec_lines_from_pandas = partialmethod(
        add_properties_from_pandas,
        parent_class_id=ClassEnum.System,
        child_class_id=ClassEnum.Line,
        collection_id=CollectionEnum.SystemLines,
        parent_name='System',
        default_category_colname='Category',
        default_name_colname='Name',
    )

    add_gas_lines_from_pandas = partialmethod(
        add_properties_from_pandas,
        parent_class_id=ClassEnum.System,
        child_class_id=ClassEnum.GasPipeline,
        collection_id=CollectionEnum.SystemGasPipelines,
        parent_name='System',
        default_category_colname='Category',
        default_name_colname='Name',
    )

    def add_memberships_from_pandas(self,
                                   input_df_path: Union[str, pd.DataFrame],
                                   collection_id,
                                   default_parent_name_colname='parent_name',
                                   default_child_name_colname='child_name',
                                   ):
        df = Plexos.load_df(input_df_path)
        for _, row in df.iterrows():
            Plexos.add_membership(
                self,
                collection_id=collection_id,
                parent_name=row[default_parent_name_colname],
                child_name=row[default_child_name_colname],
            )
    
    def add_objects_from_pandas(self,
                                input_df_path: Union[str, pd.DataFrame],
                                class_id,
                                default_name_colname='Name',
                                default_category_colname='Category',
                                default_description_colname='description',
                                ):
        df = Plexos.load_df(input_df_path)

        if not default_category_colname in df.columns:
            empty_category = True
        else:
            empty_category = False

        if not default_description_colname in df.columns:
            empty_description = True
        else:
            empty_description = False

        for _, row in df.iterrows():
            if empty_category:
                category = ''
            else:
                category = row[default_category_colname]
            if empty_description:
                description = ''
            else:
                description = row[default_description_colname]
            
            Plexos.add_object(
                self,
                object_name=row[default_name_colname],  
                class_id=class_id, 
                add_system_membership=True,  
                category=category,  
                description=description, 
            ) 
    
    def end(self):
        self.database.Close()

    
    # def run(self,plexos_path,file_name,folder_name,model_name):
    #     self.sp.call([os.path.join(plexos_path, 'PLEXOS64.exe'), file_name, r'\n', r'\o', 
    #                   folder_name, r'\m', model_name])
        
import os
model=Plexos('D:/PLEXOS2.xml')    
provinces = ['Xinjiang', 'Heilongjiang', 'Anhui', 'Liaoning', 'Guizhou', 'Chongqing',
            'Henan', 'Jiangxi', 'Shaanxi', 'Jiangsu', 'Shandong', 'Guangxi', 'Xizang',
            'Inner Mongolia', 'Shanxi', 'Hebei', 'Shanghai', 'Zhejiang', 'Jilin', 'Hunan',
            'Guangdong', 'Sichuan', 'Qinghai', 'Ningxia', 'Hubei', 'Yunnan', 'Fujian',
            'Gansu', 'Tianjin', 'Hainan', 'Beijing']

if 1:
    model.create_database()

if 0:
    model.modify_database()

if 1:
    '''添加省份'''
    regions_df = pd.DataFrame(columns=['Name', 'Load'])
    regions_df['Name'] = provinces
    regions_df['Load'] = 0
    nodes_df = pd.DataFrame(columns=['Name', 'Load Participation Factor'])
    nodes_df['Name'] = provinces
    nodes_df['Load Participation Factor'] = 1
    model.add_nodes_from_pandas(nodes_df)
    model.add_regions_from_pandas(regions_df)
    for prov in provinces:
        model.add_membership(CollectionEnum.NodeRegion, prov, prov)
if 1:
    model.end()


ppl_types = [
    'coal', 
    'oil_gas', 
    'hydro',  
    'nuclear', 
    'biomass',
    'concentrated_solar_pv', 
    'distributed_solar_pv' ,
    'off_shore_wind',
    'on_shore_wind'
    ]   

capacity_factor_timeseries={
    'concentrated_solar_pv':'E:/solar',
    'distributed_solar_pv':'E:/solar',
    'off_shore_wind':'E:/windOff',
    'on_shore_wind':'E:/windOn',
    'hydro':'E:/hydro cf plexos'
}

def add_ppl(ppl_type):
    path = f'E:/preprocessed_updated/{ppl_type}.csv'
    df = pd.read_csv(path).iloc[:, 1:]
    if df.isnull().values.any():
        print("发现空值的行:")
        print(df[df.isnull().any(axis=1)])
    model.add_generators_from_pandas(df)
    for prov in provinces:
        prov_df = df[df['Province'] == prov]
        for n in prov_df['Name'].values:
            model.add_membership(int(CollectionEnum.GeneratorNodes), n, prov)
    if ppl_type in ['hydro','concentrated_solar_pv', 'distributed_solar_pv','off_shore_wind','on_shore_wind']:
        base_path=capacity_factor_timeseries[ppl_type]
        df['datafile']=df['Province'].apply(
            lambda x:f'{base_path}/{x.lower()}_reorganized.csv' 
            if os.path.exists(f'{base_path}/{x.lower()}_reorganized.csv')
            else None)
        
        for _, row in df.iterrows():
            model.add_property(
            parent_class_id=int(ClassEnum.System),
            child_class_id=int(ClassEnum.Generator),
            collection_id=int(CollectionEnum.SystemGenerators),
            parent_name='System',
            child_name=row['Name'],
            property_name='Max Capacity Factor', 
            property_value=0.0,
            category=row['Category'],
            datafile=row['datafile']
    )

if 1:
    for ppl in ppl_types:
        model.modify_database()
        print('Adding', ppl)
        add_ppl(ppl)
        model.end()

if 1:
    model.modify_database()
    for file in ppl_types:
        path = f'E:/preprocessed_updated/{file}_fuel_cost'
        df = pd.read_csv(f'{path}.csv')
        print(f'Adding Fuel: {file}')
        sps_fuel_cost = ['Category', 'Name']
        properties = [i for i in df.columns if i not in sps_fuel_cost]
        for category, group in df.groupby('Category'):
            row = group.iloc[0]
            for prop in properties:
                model.add_property(
                    parent_class_id=int(ClassEnum.System),
                    child_class_id=int(ClassEnum.Fuel),
                    collection_id=int(CollectionEnum.SystemFuels),
                    parent_name="System",
                    child_name=str(category),
                    property_name=prop,
                    property_value=float(row[prop])
                )  
        for _, row in df.iterrows():
            model.add_membership(
                int(CollectionEnum.GeneratorFuels),
                str(row['Name']),
                str(row['Category'])
            )
    
    model.end()

if 1:
    model.modify_database()

    for sto in ['pumped_hydro','battery']:
        print('Adding', sto)
        path = f'E:/preprocessed_updated/{sto}.csv'
        df = pd.read_csv(path).iloc[:, 1:]
        if df.isnull().values.any():
            print("发现空值的行:")
            print(df[df.isnull().any(axis=1)])
        if df['Max Power'].dtype == 'object':
            df['Max Power'] = df['Max Power'].str.replace(',', '') .astype(int)
        
        model.add_properties_from_pandas(
            df.iloc[: ,1:], 
            parent_class_id=int(ClassEnum.System), 
            child_class_id=int(ClassEnum.Battery), 
            collection_id=int(CollectionEnum.SystemBatteries),
            parent_name=str('System'),
            default_category_colname=str('Category'),
            default_name_colname=str('Name')
            )
     
        for _, i in df.iterrows():    
            model.add_membership(int(CollectionEnum.BatteryNodes), str(i.Name), str(i.Province))
    model.end()

model.modify_database()
df = pd.read_csv('E:/preprocessed/transmission.csv').iloc[:,1:]
sps=['Name','Category','from_node','to_node']
properties=[i for i in df.columns if i not in sps]
for ind, row in df.iterrows():
    for prop in properties:
        model.add_property(
            parent_class_id=int(ClassEnum.System), 
            child_class_id=int(ClassEnum.Line), 
            collection_id=int(CollectionEnum.SystemLines),
            parent_name=str('System'),
            child_name=str(row['Name']),
            property_name=prop, 
            property_value=float(row[prop]),
            category=str(row.Category)
    )   
    model.add_membership(
        int(CollectionEnum.LineNodeFrom),
        str(row['Name']),
        str(row.from_node),
    )
    model.add_membership(
        int(CollectionEnum.LineNodeTo),
        str(row['Name']),
        str(row.to_node),
    )
if 1:
    model.end()

# 改变输入数据格式to match plexos
# import os
# import pandas as pd
# folder_name='E:/hydro cf plexos'
# for filename in os.listdir(folder_name):
#     old_path=os.path.join(folder_name,filename)
#     new_name=filename.replace('hydro_','',1).lower()
#     new_path=os.path.join(folder_name,new_name)
#     os.rename(old_path,new_path)
# folder_name='E:/hydro cf plexos/'
# for filename in os.listdir(folder_name):
#     df=pd.read_csv(f'{folder_name}{filename}')
#     df=df.iloc[:,1:]
#     df.to_csv(f'{folder_name}{filename}',index=False)

# import os
# ppl_types = [
#     'coal', 
#     'oil_gas', 
#     'hydro',  
#     'nuclear', 
#     'biomass',
#     'concentrated_solar_pv', 
#     'distributed_solar_pv' ,
#     'off_shore_wind',
#     'on_shore_wind'
#     ]   
# folder_name='E:/preprocessed_updated/'
# for files in ppl_types:
#     df=pd.read_csv(f'{folder_name}{files}.csv')
#     df['Max Units Retired']=df['Units']
#     df['Units']=0
#     df['Economic Life']=20
#     df.to_csv(f'{folder_name}{files}.csv',index=False)
    